# BuyNest REST API

Use http://127.0.0.1:8000/api/ as the base URL. Send JSON unless uploading a file. Include the trailing slash. Authenticated calls use the Authorization header with value `Bearer <access>`. Validation errors use HTTP 400, missing authentication 401, forbidden access 403 and inaccessible customer resources 404. Details for individual records use the integer id. Use the order UUID for display and reconciliation.

## Data model

- Django User holds the email-based username, first_name (full display name), password hash, active state and staff flag. Each Address belongs to one user.
- Category has many Products. Product stores SKU, slug, description, brand, stock, regular price, optional discount price, visibility and creation time. Photo belongs to Product. API deletion deactivates catalog entries.
- Cart, Wish and Review each have a unique user/product pair. Cart stores quantity. Review stores rating, text and creation time.
- Order holds a UUID, owner, status, timestamp, address snapshot, shipping and total. Item captures product, name, quantity and unit price. Historical item references protect purchased products from deletion.
- Each Order has one Payment containing method, status and unique gateway order, payment and refund identifiers. Amount comes from Order.total.
- Subscriber stores a unique email. Inquiry holds email and message. Simple JWT manages outstanding and revoked refresh tokens.

## Authentication and contact

| Method and path | Body or behavior |
| --- | --- |
| POST auth/register/ | name, email, password, confirm. Returns access and refresh |
| POST auth/login/ | email, password. Returns access and refresh |
| POST auth/token/refresh/ | refresh. Replace both stored tokens after rotation |
| POST auth/logout/ | Authenticated. Send refresh to blacklist it |
| GET, PATCH auth/profile/ | Authenticated. Send name and email together for edits |
| POST auth/password/ | Authenticated. Send current, password and confirm. Sign in again |
| POST auth/subscribe/ | email |
| POST auth/contact/ | email and message |

## Catalog

Public reads unless indicated. Writes require staff except purchased-product reviews.

| Method and path | Body or behavior |
| --- | --- |
| GET, POST categories/ | List or create with name, description, optional image and active |
| GET, PUT, PATCH, DELETE categories/{id}/ | Category details or administration |
| GET, POST products/ | List or create with name, slug, sku, brand, category ID, description, price, optional discount, stock and active |
| GET, PUT, PATCH, DELETE products/{id}/ | Read, replace, update or deactivate. PATCH with stock for inventory |
| POST products/{id}/images/ | Multipart image field |
| GET, POST products/{id}/reviews/ | List or upsert rating from 1 to 5 and body. Requires delivery for writes |
| GET testimonials/ | Latest three public reviews |
| GET options/ | Online payment availability |

Product queries support q, category, min, max, page and sort. Sort accepts new, best, trending, deals, low or high. Staff can include hidden products with all=1. Responses have count, previous, next and results with 12 products per page.

## Customer resources

All routes below require authentication. The server infers ownership from the JWT.

| Method and path | Body or behavior |
| --- | --- |
| GET, POST addresses/ | name, phone, street, city, state and six-digit Indian pin |
| GET, PUT, PATCH, DELETE addresses/{id}/ | Manage one saved address |
| GET, POST cart/items/ | Return items and totals or add product ID and quantity |
| PATCH, DELETE cart/items/{id}/ | Set quantity or remove by cart row ID |
| GET, POST wishlist/ | Return items or add product ID |
| DELETE wishlist/{id}/ | Remove by wishlist row ID |
| GET, POST orders/ | History or checkout. Send address ID and method COD or Razorpay |
| GET orders/{id}/ | Order with payment, items and shipping address |
| POST orders/{id}/cancel/ | Empty object for an eligible unpaid order |
| POST orders/{id}/payment/ | Use action start, verify or sync as described below |

Example request sequence after obtaining an access token and saving an address. Replace example IDs with actual response IDs.

```http
POST /api/cart/items/
Content-Type: application/json
Authorization: Bearer <access>

{"product":1,"quantity":2}
```

```http
POST /api/orders/
Content-Type: application/json
Authorization: Bearer <access>

{"address":1,"method":"COD"}
```

## Payments and staff

For a Razorpay order, start creates or reuses the provider order. It returns the public key, order_id, currency and amount in paise. Pass the response to Checkout. Send action verify with razorpay_payment_id, razorpay_order_id and razorpay_signature. Django validates the signature against its stored order reference and fetches the payment to check currency, amount, ownership and capture. Use action sync to recover an already captured payment with a missing client callback. Repeated successful verification of the same reference is idempotent.

POST payments/webhook/ accepts a raw Razorpay JSON body with the X-Razorpay-Signature header using a separate webhook secret. Enable payment.captured events.

| Staff route | Behavior |
| --- | --- |
| GET admin/dashboard/ | Customer, product and order counts, pending count, low stock, revenue, daily sales and status totals |
| GET admin/orders/ | All orders newest first |
| GET admin/orders/{id}/ | Full order |
| PATCH admin/orders/{id}/ | Send status for the next eligible stage, Cancelled or Refunded |
| POST admin/orders/{id}/cancel/ | Cancel an eligible order |
| POST admin/orders/{id}/payment/ | Use action sync for reconciliation |

The HTML management site is at /admin/ outside the API prefix. It uses Django sessions and CSRF protection. Read [the operator guide](README.md) before processing a refund.

