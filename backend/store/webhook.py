import hmac
import os
import re

from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework.decorators import (
    api_view,
    authentication_classes,
    permission_classes,
    throttle_classes,
)
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from .api import check
from .models import Order
from .orders import capture, enabled, gateway


@api_view(["POST"])
@authentication_classes([])
@permission_classes([AllowAny])
@throttle_classes([])
@transaction.atomic
def webhook(request):
    secret = os.environ.get("RAZORPAY_WEBHOOK_SECRET", "")
    check(secret and enabled(), "Payments disabled")
    expected = hmac.digest(secret.encode(), request.body, "sha256").hex().encode()
    check(
        hmac.compare_digest(
            expected, request.headers.get("X-Razorpay-Signature", "").encode()
        ),
        "Invalid webhook signature",
    )
    if request.data.get("event") != "payment.captured":
        return Response({})
    entity = request.data.get("payload", {}).get("payment", {}).get("entity", {})
    ref = entity.get("id", "")
    check(
        re.fullmatch("pay_[A-Za-z0-9]+", ref) and entity.get("order_id"),
        "Missing payment data",
    )
    order = get_object_or_404(
        Order.objects.select_for_update(), payment__gateway=entity["order_id"]
    )
    pay = order.payment
    if pay.reference:
        check(pay.reference == ref, "Unexpected second capture")
        return Response({})
    capture(order, gateway("payments/" + ref), ref)
    return Response({})
