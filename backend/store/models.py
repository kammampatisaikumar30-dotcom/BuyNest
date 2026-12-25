import uuid

from django.contrib.auth.models import User
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models as m

from .storage import validate_image


def owner():
    return m.ForeignKey(User, on_delete=m.CASCADE)


def money():
    return m.DecimalField(
        max_digits=14, decimal_places=2, validators=[MinValueValidator(0)]
    )


class Category(m.Model):
    name = m.CharField(max_length=80, unique=True)
    description = m.TextField(blank=True)
    image = m.ImageField(
        validators=[validate_image], blank=True, upload_to="categories/"
    )
    active = m.BooleanField(default=True)

    def __str__(self):
        return self.name


class Product(m.Model):
    name = m.CharField(max_length=150)
    slug = m.SlugField(unique=True, max_length=180)
    sku = m.CharField(max_length=50, unique=True)
    brand = m.CharField(max_length=80)
    category = m.ForeignKey(Category, on_delete=m.PROTECT)
    description = m.TextField()
    price = money()
    discount = m.DecimalField(
        max_digits=14,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(1)],
    )
    stock = m.PositiveIntegerField()
    active = m.BooleanField(default=True)
    created = m.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            m.CheckConstraint(
                condition=m.Q(price__gte=1)
                & (
                    m.Q(discount=None) | m.Q(discount__lt=m.F("price"), discount__gte=1)
                ),
                name="valid_price",
            )
        ]

    def __str__(self):
        return self.name


class Photo(m.Model):
    product = m.ForeignKey(Product, on_delete=m.CASCADE, related_name="photos")
    image = m.ImageField(validators=[validate_image], upload_to="products/")


class Selection(m.Model):
    user = owner()
    product = m.ForeignKey(Product, on_delete=m.CASCADE)

    class Meta:
        abstract = True
        unique_together = ("user", "product")


class Cart(Selection):
    quantity = m.PositiveIntegerField(validators=[MinValueValidator(1)])


class Wish(Selection):
    pass


class Address(m.Model):
    user = owner()
    name = m.CharField(max_length=120)
    phone = m.CharField(max_length=16)
    street = m.CharField(max_length=250)
    city = m.CharField(max_length=100)
    state = m.CharField(max_length=100)
    pin = m.CharField(max_length=6)


states = "Pending Confirmed Processing Shipped Delivered Cancelled Refunded".split()


class Order(m.Model):
    user = m.ForeignKey(User, on_delete=m.PROTECT)
    number = m.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    address = m.JSONField()
    status = m.CharField(
        max_length=20, choices=[(s, s) for s in states], default="Pending"
    )
    created = m.DateTimeField(auto_now_add=True)
    shipping = money()
    total = money()


class Item(m.Model):
    order = m.ForeignKey(Order, on_delete=m.CASCADE, related_name="items")
    product = m.ForeignKey(Product, on_delete=m.PROTECT)
    name = m.CharField(max_length=150)
    price = money()
    quantity = m.PositiveIntegerField()


class Payment(m.Model):
    order = m.OneToOneField(Order, on_delete=m.CASCADE, related_name="payment")
    method = m.CharField(max_length=15)
    status = m.CharField(max_length=20, default="Unpaid")
    gateway = m.CharField(max_length=100, unique=True, null=True)
    reference = m.CharField(max_length=100, unique=True, null=True)
    refund = m.CharField(max_length=100, unique=True, null=True)


class Review(Selection):
    rating = m.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)]
    )
    body = m.TextField(max_length=1500)
    created = m.DateTimeField(auto_now_add=True)


class Subscriber(m.Model):
    email = m.EmailField(unique=True)


class Inquiry(m.Model):
    email = m.EmailField()
    message = m.TextField(max_length=2000)
