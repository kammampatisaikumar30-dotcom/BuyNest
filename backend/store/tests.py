import hmac
from io import BytesIO
from secrets import token_urlsafe
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from PIL import Image
from rest_framework.test import APITestCase

from .models import Address, Cart, Category, Order, Product, User


@override_settings(PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"])
class StoreTests(APITestCase):
    def setUp(self):
        self.u = User.objects.create_user("buyer@example.org")
        self.other = User.objects.create_user("other@example.org")
        self.staff = User.objects.create_user("staff@example.org", is_staff=True)
        self.cat = Category.objects.create(name="Music")
        self.x = Product.objects.create(
            name="Headphones",
            price=600,
            discount=500,
            stock=2,
            category=self.cat,
            sku="H",
            brand="Test",
            slug="headphones",
            description="Stereo",
        )
        self.addr = Address.objects.create(
            user=self.u,
            name="Buyer",
            street="1 Road",
            city="City",
            state="State",
            phone="9876543210",
            pin="123456",
        )
        self.client.force_authenticate(self.u)

    def call(self, path, data=None, code=200, method=None):
        response = getattr(self.client, method or ("get" if data is None else "post"))(
            "/api/" + path, data, format="json"
        )
        self.assertEqual(response.status_code, code, getattr(response, "data", None))
        return getattr(response, "data", None)

    def add(self, n=1):
        return self.call("cart/items/", dict(product=self.x.pk, quantity=n))

    def order(self, method="COD"):
        self.add(2)
        return self.call(
            "orders/", dict(address=self.addr.id, method=method, total=1), 201
        )

    def stock(self, n):
        self.x.refresh_from_db()
        self.assertEqual(self.x.stock, n)

    def test_auth(self):
        self.client.force_authenticate(None)
        pw = token_urlsafe(20)
        d = dict(email="New@example.org", name="New User", password=pw, confirm=pw)
        self.call("auth/register/", dict(d, email="invalid"), 400)
        self.call("auth/register/", dict(d, confirm=""), 400)
        self.call("auth/register/", d)
        self.call("auth/register/", dict(d, email=d["email"].lower()), 400)
        self.assertNotEqual(User.objects.get(username="new@example.org").password, pw)
        t = self.call("auth/login/", d)
        t = self.call("auth/token/refresh/", dict(refresh=t["refresh"]))
        self.client.credentials(HTTP_AUTHORIZATION="Bearer " + t["access"])
        self.assertFalse(self.call("auth/profile/")["staff"])
        self.call("auth/logout/", dict(refresh=t["refresh"]))
        self.call("auth/token/refresh/", dict(refresh=t["refresh"]), 401)

    def test_listing(self):
        self.client.force_authenticate(None)
        self.assertEqual(self.call("products/?q=phone&sort=best")["count"], 1)
        self.assertEqual(self.call("products/?max=499")["count"], 0)
        self.assertEqual(self.call("products/?sort=trending")["count"], 1)
        self.assertEqual(self.call(f"products/{self.x.id}/")["name"], self.x.name)
        self.call("cart/items/", code=401)

    def test_permissions(self):
        self.call("admin/dashboard/", code=403)
        self.call("products/", {}, 403)
        self.call("categories/", {}, 403)
        self.call("admin/orders/", code=403)
        self.client.force_authenticate(self.staff)
        self.call("admin/dashboard/")
        c = self.call("categories/", dict(name="Travel"), 201)
        x = self.call(
            "products/",
            dict(
                name="Bag",
                sku="T",
                brand="Test",
                category=c["id"],
                slug="bag",
                price=50,
                description="Blue",
                stock=1,
            ),
            201,
        )
        url = "products/" + str(x["id"]) + "/"
        self.call(url, dict(stock=2), method="patch")
        self.call(url, code=204, method="delete")
        self.call(url, code=404)

    def test_cart(self):
        id = self.add()["items"][0]["id"]
        self.assertEqual(self.call("cart/items/")["total"], 579)
        self.call("cart/items/", dict(product=self.x.id, quantity=2), 400)
        url = f"cart/items/{id}/"
        self.assertEqual(
            self.call(url, dict(quantity=2), method="patch")["total"], 1000
        )
        self.client.force_authenticate(self.other)
        self.call(url, code=404, method="delete")
        self.client.force_authenticate(self.u)
        self.assertFalse(self.call(url, method="delete")["items"])

    def test_wish(self):
        row = self.call("wishlist/", dict(product=self.x.pk))["items"][0]
        self.assertEqual(len(self.call("wishlist/")["items"]), 1)
        self.call("wishlist/" + str(row["id"]) + "/", method="delete")
        self.assertFalse(self.call("wishlist/")["items"])

    def test_rollback(self):
        self.add(2)
        Product.objects.update(stock=1)
        self.call("orders/", dict(address=self.addr.pk, method="COD"), 400)
        self.assertTrue(Cart.objects.exists())
        self.assertFalse(Order.objects.exists())
        self.stock(1)

    def test_cancel(self):
        o = self.order()
        self.assertEqual(o["total"], "1000.00")
        self.stock(0)
        path = "orders/" + str(o["id"]) + "/"
        self.client.force_authenticate(self.other)
        self.call(path, code=404)
        self.call(path + "cancel/", {}, 404)
        self.call(f"addresses/{self.addr.id}/", code=404)
        self.client.force_authenticate(self.u)
        self.call(path + "cancel/", {})
        self.call(path + "cancel/", {}, 400)
        self.stock(2)

    def test_delivery(self):
        o = self.order()
        url = f"products/{self.x.pk}/reviews/"
        data = dict(body="Great", rating=5)
        self.call(url, data, 400)
        self.client.force_authenticate(self.staff)
        for status in ["Confirmed", "Processing", "Shipped", "Delivered"]:
            self.call(
                "admin/orders/" + str(o["id"]) + "/",
                dict(status=status),
                method="patch",
            )
        self.assertEqual(self.call("admin/dashboard/")["revenue"], 1000)
        self.client.force_authenticate(self.u)
        self.call(url, data)
        self.assertEqual(self.call(f"products/{self.x.id}/")["rating"], 5)
        self.assertEqual(len(self.call("testimonials/")), 1)

    @patch("store.orders.gateway")
    def test_payment(self, g):
        key = token_urlsafe()
        with patch("store.orders.keys", return_value=("rzp_test_fake", key)):
            o = self.order("Razorpay")
            url = "orders/" + str(o["id"]) + "/payment/"
            g.return_value = {"id": "order_demo"}
            self.call(url, dict(action="start"))
            self.call(url, dict(action="start"))
            g.assert_called_once()
            d = dict(
                action="verify",
                razorpay_order_id="order_demo",
                razorpay_payment_id="pay_demo",
                razorpay_signature="invalid",
            )
            self.call(url, d, 400)
            d["razorpay_signature"] = hmac.digest(
                key.encode(), b"order_demo|pay_demo", "sha256"
            ).hex()
            g.return_value = dict(
                id="pay_demo",
                amount=1,
                currency="INR",
                order_id="order_demo",
                status="captured",
            )
            self.call(url, d, 400)
            g.return_value.update(amount=100000, status="failed")
            self.call(url, d, 400)
            g.return_value.update(status="captured")
            self.assertEqual(self.call(url, d)["payment"]["status"], "Paid")
            self.call(url, d)
            self.stock(0)
            self.client.force_authenticate(self.staff)
            g.return_value = dict(
                items=[
                    dict(
                        status="processed",
                        payment_id="pay_demo",
                        id="rfnd_1",
                        amount=100000,
                    )
                ]
            )
            self.call(
                "admin/orders/" + str(o["id"]) + "/",
                dict(status="Refunded"),
                method="patch",
            )
            self.stock(2)

    @patch.dict("os.environ", CLOUDINARY_URL="")
    def test_upload(self):
        self.client.force_authenticate(self.staff)
        f = BytesIO()
        Image.new("RGB", (30, 30)).save(f, "PNG")
        with TemporaryDirectory() as tmp, override_settings(MEDIA_ROOT=tmp):
            for raw, code in [(b"broken", 400), (f.getvalue(), 200)]:
                res = self.client.post(
                    f"/api/products/{self.x.pk}/images/",
                    {"image": SimpleUploadedFile("a.png", raw, "image/png")},
                    format="multipart",
                )
                self.assertEqual(res.status_code, code, res.data)

    @patch("store.orders.gateway")
    @patch("store.webhook.gateway")
    def test_late_capture(self, fetch, g):
        import json

        key = token_urlsafe()
        with patch.dict(
            "os.environ",
            RAZORPAY_KEY_ID="rzp_test_demo",
            RAZORPAY_KEY_SECRET=key,
            RAZORPAY_WEBHOOK_SECRET=key,
        ):
            o = self.order("Razorpay")
            path = "orders/" + str(o["id"]) + "/"
            g.return_value = dict(id="order_late")
            self.call(path + "payment/", dict(action="start"))
            g.return_value = dict(items=[])
            self.call(path + "cancel/", {})
            self.stock(2)
            fetch.return_value = dict(
                id="pay_late",
                order_id="order_late",
                amount=100000,
                currency="INR",
                status="captured",
            )
            raw = json.dumps(
                dict(
                    event="payment.captured",
                    payload=dict(payment=dict(entity=fetch.return_value)),
                )
            ).encode()
            signature = hmac.digest(key.encode(), raw, "sha256").hex()
            for sig, code in [("invalid", 400), (signature, 200), (signature, 200)]:
                res = self.client.post(
                    "/api/payments/webhook/",
                    raw,
                    content_type="application/json",
                    HTTP_X_RAZORPAY_SIGNATURE=sig,
                )
                self.assertEqual(res.status_code, code, res.data)
            self.assertEqual(self.call(path)["payment"]["status"], "Refund required")
            self.client.force_authenticate(self.staff)
            g.return_value = dict(
                items=[
                    dict(
                        status="processed",
                        payment_id="pay_late",
                        id="rfnd_2",
                        amount=100000,
                    )
                ]
            )
            self.call("admin/" + path, dict(status="Refunded"), method="patch")
            self.stock(2)

    def test_addresses_and_profile(self):
        d = dict(name="New Name", email="name@example.org")
        self.assertEqual(
            self.call("auth/profile/", d, method="patch")["name"], d["name"]
        )
        self.call("addresses/", dict(name="Invalid", phone="n/a"), 400)
        url = f"addresses/{self.addr.pk}/"
        self.call(url, dict(city="Pune"), method="patch")
        self.assertEqual(self.call(url)["city"], "Pune")
        self.call(url, code=204, method="delete")
        self.call("auth/subscribe/", dict(email=d["email"]))
        self.call("auth/contact/", dict(email=d["email"], message="When does it ship?"))

    def test_password(self):
        current = token_urlsafe()
        self.u.set_password(current)
        self.u.save()
        new = token_urlsafe()
        self.call("auth/password/", dict(current=current, password=new, confirm=new))
        self.u.refresh_from_db()
        self.assertTrue(self.u.check_password(new))
