import hmac
import os
import re

import requests
from django.db import transaction
from django.db.models import Count, F, Sum
from django.db.models.functions import TruncDate
from django.shortcuts import get_object_or_404
from rest_framework import permissions as p
from rest_framework import serializers as s
from rest_framework import viewsets
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.response import Response

from .api import Shipping, check, integer, schema, totals
from .models import Address, Cart, Item, Order, Payment, Product, User, states


def keys():
    return os.getenv("RAZORPAY_KEY_ID", ""), os.getenv("RAZORPAY_KEY_SECRET", "")


def enabled():
    return keys()[0].startswith("rzp_test_") and bool(keys()[1])


def gateway(path, data=None):
    check(enabled(), "Configure Razorpay test credentials")
    try:
        res = requests.request(
            "GET" if data is None else "POST",
            "https://api.razorpay.com/v1/" + path,
            auth=keys(),
            json=data,
            timeout=10,
        )
        res.raise_for_status()
        return res.json()
    except (requests.RequestException, ValueError):
        raise s.ValidationError(
            "Gateway unavailable. Check order status before retrying."
        )


def amount(o):
    return int(o.total * 100)


def verify(o, d):
    pay = o.payment
    ref = d.get("razorpay_payment_id")
    check(
        pay.gateway
        and pay.gateway == d.get("razorpay_order_id")
        and re.fullmatch("pay_[A-Za-z0-9]+", str(ref)),
        "Invalid transaction",
    )
    signature = hmac.digest(
        keys()[1].encode(), f"{pay.gateway}|{ref}".encode(), "sha256"
    ).hex()
    check(
        hmac.compare_digest(
            signature.encode(), str(d.get("razorpay_signature")).encode()
        ),
        "Invalid signature",
    )
    if pay.status == "Paid":
        check(pay.reference == ref, "Already paid")
        return
    check(o.status == "Pending", "Order closed")
    capture(o, gateway("payments/" + ref), ref)


def capture(o, result, ref):
    pay = o.payment
    check(
        result.get("id") == ref
        and result.get("order_id") == pay.gateway
        and result.get("amount") == amount(o)
        and result.get("currency") == "INR"
        and result.get("status") == "captured"
        and not result.get("amount_refunded"),
        "Payment not captured or amount mismatch",
    )
    pay.reference = ref
    pay.status = "Refund required" if o.status == "Cancelled" else "Paid"
    pay.save()
    if o.status != "Cancelled":
        o.status = "Confirmed"
    o.save()


def transition(o, target, staff):
    pay = o.payment
    if target in ["Cancelled", "Refunded"]:
        late = o.status == "Cancelled" and pay.status == "Refund required"
        check(
            late or o.status in ["Pending", "Confirmed", "Processing"],
            "Order cannot be cancelled",
        )
        if late or pay.status == "Paid":
            check(
                staff and target == "Refunded" and pay.method == "Razorpay",
                "A staff refund is required",
            )
            # Only finalize an independently processed full refund
            data = gateway("payments/" + pay.reference + "/refunds")
            refund = next(
                (
                    x
                    for x in data.get("items", [])
                    if x["status"] == "processed"
                    and x["payment_id"] == pay.reference
                    and x["amount"] == amount(o)
                ),
                None,
            )
            check(refund, "Process a full refund in Razorpay first")
            pay.refund = refund["id"]
            pay.status = "Refunded"
        else:
            check(target == "Cancelled", "Unpaid order")
            if pay.gateway:
                result = gateway("orders/" + pay.gateway + "/payments")
                check(
                    all(x["status"] == "failed" for x in result["items"]),
                    "Payment in progress or captured. Reconcile first.",
                )
            pay.status = "Cancelled"
        pay.save()
        if not late:
            for x in o.items.order_by("product_id"):
                Product.objects.filter(pk=x.product_id).update(
                    stock=F("stock") + x.quantity
                )
    else:
        check(
            staff
            and o.status in states[:4]
            and target == states[states.index(o.status) + 1]
            and (pay.method == "COD" or pay.status == "Paid"),
            "Invalid status transition",
        )
        if target == "Delivered" and pay.method == "COD":
            pay.status = "Paid"
            pay.save()
    o.status = target
    o.save()


class Summary(schema(Order)):
    payment = schema(Payment)(read_only=True)
    items = schema(Item)(many=True, read_only=True)


class Orders(viewsets.ReadOnlyModelViewSet):
    serializer_class = Summary

    def get_queryset(self):
        return (
            Order.objects.filter(user=self.request.user)
            .select_related("payment")
            .prefetch_related("items")
            .order_by("-created")
        )

    def locked(self, pk):
        q = Order.objects.select_for_update()
        if not self.request.user.is_staff:
            q = q.filter(user=self.request.user)
        return get_object_or_404(q, pk=integer(pk))

    @transaction.atomic
    def create(self, r):
        User.objects.select_for_update().get(pk=r.user.pk)
        method = r.data.get("method")
        check(
            method == "COD" or (method == "Razorpay" and enabled()),
            "Select an available payment method",
        )
        addr = get_object_or_404(
            Address, user=r.user, id=integer(r.data.get("address"))
        )
        rows = list(
            Cart.objects.select_for_update()
            .filter(user=r.user)
            .select_related("product", "product__category")
            .order_by("product_id")
        )
        check(rows, "Your cart is empty")
        t = totals(rows)
        order = Order.objects.create(
            user=r.user,
            address=Shipping(addr).data,
            shipping=t["shipping"],
            total=t["total"],
        )
        Payment.objects.create(order=order, method=method)
        for row in rows:
            x = row.product
            check(
                x.active and x.category.active and x.stock >= row.quantity,
                "Unavailable product or insufficient stock",
            )
            Item.objects.create(
                order=order,
                product=x,
                quantity=row.quantity,
                name=x.name,
                price=x.discount or x.price,
            )
            Product.objects.filter(pk=x.id).update(stock=F("stock") - row.quantity)
            row.delete()
        return Response(Summary(order).data, 201)

    @action(detail=True, methods=["post"])
    @transaction.atomic
    def cancel(self, r, pk=None):
        o = self.locked(pk)
        transition(o, "Cancelled", False)
        return Response(Summary(o).data)

    @action(detail=True, methods=["post"])
    @transaction.atomic
    def payment(self, r, pk=None):
        o = self.locked(pk)
        pay = o.payment
        check(pay.method == "Razorpay" and enabled(), "Online payment unavailable")
        op = r.data.get("action")
        if op == "verify":
            verify(o, r.data)
        else:
            check(o.status == "Pending", "Order closed")
            if op == "start":
                if not pay.gateway:
                    pay.gateway = gateway(
                        "orders",
                        dict(receipt=str(o.number), currency="INR", amount=amount(o)),
                    )["id"]
                    pay.save()
                return Response(
                    dict(
                        key=keys()[0],
                        order_id=pay.gateway,
                        amount=amount(o),
                        currency="INR",
                    )
                )
            elif op == "sync" and pay.gateway:
                payments = gateway("orders/" + pay.gateway + "/payments")["items"]
                found = next((x for x in payments if x["status"] == "captured"), None)
                check(found, "No captured payment found")
                capture(o, found, found["id"])
            else:
                check(False, "Invalid action")
        return Response(Summary(o).data)


class StaffOrders(Orders):
    permission_classes = [p.IsAdminUser]

    def get_queryset(self):
        return (
            Order.objects.select_related("payment")
            .prefetch_related("items")
            .order_by("-created")
        )

    @transaction.atomic
    def partial_update(self, r, pk=None):
        order = self.locked(pk)
        transition(order, r.data.get("status"), True)
        return Response(Summary(order).data)


@api_view(["GET"])
@permission_classes([p.AllowAny])
def options(r):
    return Response(dict(online=enabled()))


@api_view(["GET"])
@permission_classes([p.IsAdminUser])
def dashboard(r):
    q = Order.objects.all()
    paid = q.filter(payment__status="Paid")
    return Response(
        dict(
            customers=User.objects.filter(is_staff=False).count(),
            products=Product.objects.count(),
            orders=q.count(),
            pending=q.filter(status="Pending").count(),
            low=list(
                Product.objects.filter(stock__lt=6, active=True).values("name", "stock")
            ),
            revenue=paid.aggregate(t=Sum("total"))["t"] or 0,
            sales=paid.annotate(day=TruncDate("created"))
            .values("day")
            .annotate(value=Sum("total"))
            .order_by("day"),
            statuses=q.values("status").annotate(value=Count("id")),
        )
    )
