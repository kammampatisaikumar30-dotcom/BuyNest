from django.core.management.base import BaseCommand
from django.utils.text import slugify

from store.models import Category, Product


class Command(BaseCommand):
    def handle(self, *a, **kw):
        categories = [
            Category.objects.get_or_create(name=n)[0]
            for n in "Electronics|Fashion|Home & Living|Beauty & Personal Care|Sports & Outdoors|Toys & Games|Automotive|Books & Stationery|Health & Wellness".split(
                "|"
            )
        ]
        names = "Wireless Earbuds|Smart Watch|Laptop Backpack|Running Shoes|Digital Camera|Blue Smartphone|Everyday Hoodie|Cloud Sofa|Hydration Set|Road Trainers|Teddy Bear|Alloy Wheel|Classic Book Set|Fitness Tracker|Studio Headphones".split(
            "|"
        )
        descriptions = "Compact charging case and silicone tips for a comfortable fit|Track daily movement with a bright touch display|Padded sleeve and two deep pockets for your commute|Breathable white mesh with a cushioned sole|Capture travel memories with a lightweight interchangeable lens camera|Deep blue finish with a dual camera and 128 GB storage|Soft cotton fleece with a drawstring hood|A compact two-seat sofa in textured grey fabric|A gentle three-step routine for dry skin|Flexible black knit with a lightweight sole|Soft plush bear with embroidered details|Silver finish with a five-spoke design|Five hardcover titles for your reading corner|Monitor steps and activity on your wrist|Over-ear comfort with an adjustable padded band".split(
            "|"
        )
        for i, name in enumerate(names):
            price = [
                1499,
                2499,
                1199,
                1799,
                29999,
                18999,
                899,
                12999,
                649,
                1999,
                499,
                5999,
                999,
                1699,
                3499,
            ][i]
            Product.objects.get_or_create(
                sku=f"SS{i}",
                defaults=dict(
                    name=name,
                    slug=slugify(name),
                    category=categories[
                        [0, 0, 1, 4, 0, 0, 1, 2, 3, 4, 5, 6, 7, 8, 0][i]
                    ],
                    description=descriptions[i] + ".",
                    brand="Sphere",
                    price=price + 300 if i % 2 == 0 else price,
                    discount=price if i % 2 == 0 else None,
                    stock=4 + i,
                ),
            )
