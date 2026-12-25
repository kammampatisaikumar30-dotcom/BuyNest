from datetime import timedelta

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils.timezone import now
from rest_framework.exceptions import ValidationError

from store.models import Order
from store.orders import transition


class Command(BaseCommand):
    help = "Release unpaid online reservations older than one hour after checking the gateway."

    def handle(self, *a, **kw):
        stale = Order.objects.filter(
            created__lt=now() - timedelta(hours=1),
            status="Pending",
            payment__method="Razorpay",
        )
        for pk in stale.values_list("pk", flat=True):
            with transaction.atomic():
                order = stale.select_for_update().filter(pk=pk).first()
                if order:
                    try:
                        transition(order, "Cancelled", True)
                    except ValidationError:
                        self.stderr.write(f"Review order {pk} manually")
