from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as Invalid
from django.db import IntegrityError, transaction
from django.db.models import Avg, F, Q, Sum
from django.db.models.functions import Coalesce
from django.shortcuts import get_object_or_404
from rest_framework import permissions as p
from rest_framework import serializers as s
from rest_framework import viewsets
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response
from rest_framework_simplejwt.tokens import RefreshToken, TokenError

from .models import (
    Address,
    Cart,
    Category,
    Inquiry,
    Item,
    Photo,
    Product,
    Review,
    Subscriber,
    User,
    Wish,
)


def check(ok, msg):
    if not ok:
        raise s.ValidationError(msg)


def integer(v):
    return s.IntegerField(min_value=1, max_value=2147483647).run_validation(v)


def profile(u):
    return dict(name=u.first_name, email=u.email, staff=u.is_staff)


def password(d, u):
    value = s.CharField(trim_whitespace=False, max_length=256).run_validation(
        d.get("password")
    )
    check(value == d.get("confirm"), "Passwords must match")
    try:
        validate_password(value, u)
    except Invalid as e:
        raise s.ValidationError(e.messages)
    u.set_password(value)


def account(d, u):
    u.first_name = s.CharField(max_length=150).run_validation(d.get("name"))
    u.email = u.username = (
        s.EmailField(max_length=150).run_validation(d.get("email")).lower()
    )
    try:
        with transaction.atomic():
            u.save(update_fields=["first_name", "email", "username"] if u.pk else None)
    except IntegrityError:
        raise s.ValidationError("Email already registered")


@api_view(["POST"])
@permission_classes([p.AllowAny])
def public(r, op):
    d = r.data
    email = s.EmailField(max_length=150).run_validation(d.get("email")).lower()
    if op == "subscribe":
        Subscriber.objects.get_or_create(email=email)
        return Response({})
    if op == "contact":
        Inquiry.objects.create(
            email=email,
            message=s.CharField(max_length=2000).run_validation(d.get("message")),
        )
        return Response({})
    if op == "register":
        u = User(username=email, email=email)
        password(d, u)
        account(d, u)
    else:
        u = authenticate(
            username=email,
            password=s.CharField(trim_whitespace=False, max_length=256).run_validation(
                d.get("password")
            ),
        )
        check(u, "Incorrect email or password")
    t = RefreshToken.for_user(u)
    return Response(dict(access=str(t.access_token), refresh=str(t)))


@api_view(["GET", "PATCH", "POST"])
def me(r, op):
    u = r.user
    if op == "logout" and r.method == "POST":
        try:
            t = RefreshToken(r.data.get("refresh") or "invalid")
            check(str(t["user_id"]) == str(u.pk), "Invalid token")
            t.blacklist()
        except TokenError:
            pass
    elif op == "password" and r.method == "POST":
        check(u.check_password(r.data.get("current", "")), "Current password incorrect")
        password(r.data, u)
        u.save(update_fields=["password"])
    elif op == "profile" and r.method == "PATCH":
        account(r.data, u)
    else:
        check(op == "profile" and r.method == "GET", "Invalid operation")
    return Response(profile(u))


def schema(model, excluded=()):
    class Schema(s.ModelSerializer):
        class Meta:
            model = None
            exclude = excluded

    Schema.Meta.model = model
    return Schema


class Shipping(schema(Address, ("user",))):
    pin = s.RegexField(r"^[1-9][0-9]{5}$")
    phone = s.RegexField(r"^(?:[+]91)?[0-9]{10}$")


class Addresses(viewsets.ModelViewSet):
    serializer_class = Shipping

    def get_queryset(self):
        return Address.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class Catalog(viewsets.ModelViewSet):
    @transaction.atomic
    def update(self, request, *args, **kwargs):
        # Serialize catalog changes with stock reservations.
        get_object_or_404(
            self.serializer_class.Meta.model.objects.select_for_update(),
            pk=integer(kwargs["pk"]),
        )
        return super().update(request, *args, **kwargs)

    def get_permissions(self):
        if self.action == "reviews":
            return [p.IsAuthenticatedOrReadOnly()]
        return [
            p.AllowAny() if self.request.method in p.SAFE_METHODS else p.IsAdminUser()
        ]

    def perform_destroy(self, instance):
        instance.active = False
        instance.save(update_fields=["active"])


class Categories(Catalog):
    serializer_class = schema(Category)

    def get_queryset(self):
        return (
            Category.objects.all()
            if self.request.user.is_staff
            else Category.objects.filter(active=True)
        )


class Listing(schema(Product)):
    photos = schema(Photo)(many=True, read_only=True)
    rating = s.SerializerMethodField()
    count = s.SerializerMethodField()

    def get_rating(self, obj):
        scores = [r.rating for r in obj.review_set.all()]
        return sum(scores) / len(scores) if scores else None

    def get_count(self, obj):
        return obj.review_set.count()

    def validate(self, data):
        price = data.get("price", getattr(self.instance, "price", 0))
        discount = data.get("discount", getattr(self.instance, "discount", None))
        check(
            price >= 1 and (discount is None or discount < price),
            "Invalid price or discount",
        )
        return data


class Pages(PageNumberPagination):
    page_size = 12


class Products(Catalog):
    serializer_class = Listing
    pagination_class = Pages

    def get_queryset(self):
        d = self.request.query_params
        q = Product.objects.prefetch_related("photos", "review_set").annotate(
            cost=Coalesce("discount", "price")
        )
        if not (self.request.user.is_staff and d.get("all")):
            q = q.filter(active=True, category__active=True)
        if d.get("q"):
            q = q.filter(
                Q(name__icontains=d["q"])
                | Q(brand__icontains=d["q"])
                | Q(description__icontains=d["q"])
            )
        if d.get("category"):
            q = q.filter(category_id=integer(d["category"]))
        for key, lookup in [("min", "gte"), ("max", "lte")]:
            if d.get(key):
                q = q.filter(
                    **{"cost__" + lookup: s.DecimalField(14, 2).run_validation(d[key])}
                )
        sort = d.get("sort")
        if sort == "deals":
            q = q.exclude(discount=None)
        if sort == "best":
            q = q.annotate(
                sold=Coalesce(
                    Sum("item__quantity", filter=Q(item__order__status="Delivered")), 0
                )
            ).order_by("-sold", "id")
        elif sort == "trending":
            q = q.annotate(score=Coalesce(Avg("review__rating"), 0.0)).order_by(
                "-score", "-created"
            )
        else:
            q = q.order_by({"low": "cost", "high": "-cost"}.get(sort, "-created"), "id")
        return q

    @action(detail=True, methods=["post"])
    def images(self, r, pk=None):
        data = schema(Photo)(
            data={"image": r.data.get("image"), "product": self.get_object().pk}
        )
        data.is_valid(raise_exception=True)
        data.save()
        return Response(data.data)

    @action(
        detail=True,
        methods=["get", "post"],
        permission_classes=[p.IsAuthenticatedOrReadOnly],
    )
    def reviews(self, r, pk=None):
        product = self.get_object()
        if r.method == "POST":
            check(
                r.user.is_authenticated
                and Item.objects.filter(
                    order__user=r.user, order__status="Delivered", product=product
                ).exists(),
                "Reviews require a delivered purchase",
            )
            data = schema(Review, ("user", "product"))(data=r.data)
            data.is_valid(raise_exception=True)
            Review.objects.update_or_create(
                product=product, user=r.user, defaults=data.validated_data
            )
        return Response(
            product.review_set.order_by("-created").values(
                "rating", "body", "created", name=F("user__first_name")
            )
        )


def totals(rows):
    sub = sum(x.quantity * (x.product.discount or x.product.price) for x in rows)
    ship = 0 if not sub or sub >= 999 else 79
    return dict(subtotal=sub, shipping=ship, total=sub + ship)


class Basket(viewsets.ViewSet):
    model = Cart

    def rows(self):
        return self.model.objects.filter(user=self.request.user)

    def list(self, r):
        rows = list(
            self.rows()
            .select_related("product", "product__category")
            .prefetch_related("product__photos", "product__review_set")
        )
        return Response(
            dict(
                items=[
                    dict(
                        id=x.id,
                        quantity=getattr(x, "quantity", 1),
                        product=Listing(x.product).data,
                        available=x.product.active and x.product.category.active,
                    )
                    for x in rows
                ],
                **(totals(rows) if self.model == Cart else {}),
            )
        )

    @transaction.atomic
    def create(self, r):
        User.objects.select_for_update().get(pk=r.user.pk)
        product = get_object_or_404(
            Product.objects.select_for_update(),
            pk=integer(r.data.get("product")),
            active=True,
            category__active=True,
        )
        if self.model == Wish:
            Wish.objects.get_or_create(user=r.user, product=product)
        else:
            row, _ = Cart.objects.get_or_create(
                user=r.user, product=product, defaults={"quantity": 0}
            )
            row.quantity += integer(r.data.get("quantity", 1))
            check(row.quantity <= product.stock, "Insufficient stock")
            row.save()
        return self.list(r)

    @transaction.atomic
    def partial_update(self, r, pk=None):
        check(self.model == Cart, "Invalid operation")
        row = get_object_or_404(self.rows().select_for_update(), pk=integer(pk))
        row.quantity = integer(r.data.get("quantity"))
        check(row.quantity <= row.product.stock, "Insufficient stock")
        row.save()
        return self.list(r)

    def destroy(self, r, pk=None):
        get_object_or_404(self.rows(), pk=integer(pk)).delete()
        return self.list(r)


class Wishes(Basket):
    model = Wish


@api_view(["GET"])
@permission_classes([p.AllowAny])
def testimonials(r):
    return Response(
        Review.objects.filter(product__active=True, product__category__active=True)
        .order_by("-created")
        .values("id", "body", "product__name", "user__first_name")[:3]
    )
