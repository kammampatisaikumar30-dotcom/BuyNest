from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from rest_framework.routers import SimpleRouter
from rest_framework_simplejwt.views import TokenRefreshView

from store import api, orders
from store.webhook import webhook

router = SimpleRouter()
for prefix, view in [
    ("addresses", api.Addresses),
    ("products", api.Products),
    ("categories", api.Categories),
    ("cart/items", api.Basket),
    ("wishlist", api.Wishes),
    ("orders", orders.Orders),
    ("admin/orders", orders.StaffOrders),
]:
    router.register(prefix, view, basename=prefix.replace("/", "-"))
urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/", include(router.urls)),
    path("api/auth/token/refresh/", TokenRefreshView.as_view()),
    path("api/admin/dashboard/", orders.dashboard),
    path("api/options/", orders.options),
]
for op in "register login subscribe contact profile password logout".split():
    urlpatterns.append(
        path(
            "api/auth/" + op + "/",
            api.me if op in ["profile", "password", "logout"] else api.public,
            {"op": op},
        )
    )
urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
urlpatterns.append(path("api/testimonials/", api.testimonials))


urlpatterns.append(path("api/payments/webhook/", webhook))
