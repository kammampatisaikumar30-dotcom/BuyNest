from django.contrib import admin

from .models import (
    Category,
    Inquiry,
    Order,
    Payment,
    Photo,
    Product,
    Review,
    Subscriber,
)


class Photos(admin.TabularInline):
    model = Photo


@admin.register(Product)
class Products(admin.ModelAdmin):
    inlines = [Photos]
    list_display = ["name", "sku", "stock", "price", "active"]
    search_fields = ["name", "sku"]
    prepopulated_fields = {"slug": ["name"]}


admin.site.register([Category, Review, Subscriber, Inquiry])


@admin.register(Payment, Order)
class Ledger(admin.ModelAdmin):
    def has_add_permission(self, *a):
        return False

    def has_change_permission(self, *a):
        return False

    def has_delete_permission(self, *a):
        return False

    def get_list_display(self, request):
        return [f.name for f in self.model._meta.fields]


admin.site.site_header = "BuyNest management"

admin.site.site_title = "BuyNest"
admin.site.index_title = "BuyNest administration"
