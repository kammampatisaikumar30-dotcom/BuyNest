# BuyNest – E-Commerce Management System
Shop Smart. Live Better.

BuyNest is an Indian storefront and order management application in the BuyNest workspace. The React client uses TypeScript, Vite, Tailwind, a locally adapted shadcn-style Radix/CVA button, Lucide, React Router and TanStack Query. Django REST Framework uses JWTs for the storefront and Django sessions for the administration site. PostgreSQL is the deployment default. The existing development workspace uses SQLite.

## Start this workspace

Open two PowerShell terminals in the project root. For a fresh clone, complete the New checkout on Windows section first.

**Terminal 1**

```powershell
# Run from the BuyNest repository root
.\.venv\Scripts\python.exe backend\manage.py runserver 127.0.0.1:8000
```

**Terminal 2**

```powershell
Set-Location frontend
npm.cmd run dev -- --host 127.0.0.1
```

- [Store](http://127.0.0.1:5173) and [staff dashboard](http://127.0.0.1:5173/dashboard)
- [Django management](http://127.0.0.1:8000/admin/) and [catalog API](http://127.0.0.1:8000/api/products/)

Use Ctrl+C to stop each server. Vite proxies /api, /media, /static and /admin. Use the same hostname throughout.

### Create an administrator

From the root run the following once. Enter the **same lowercase email address** for Username and Email address, then choose a private password. The storefront uses email as username. Use a separate account for purchases.

```powershell
.\.venv\Scripts\python.exe backend\manage.py createsuperuser
```

Sign in through the storefront and open Account → Staff dashboard. The dashboard shows revenue, order counts, status charts, low inventory and fulfillment controls. Django management requires its own login with the same credentials. Add images through the product form. Django model permissions apply in Django admin. Grant staff status only to trusted store operators since it enables all staff REST operations.

## New checkout on Windows

Tested locally with Python 3.14.3, Node 24.16 and npm 11.13.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.lock
.\.venv\Scripts\python.exe backend\configure_local.py
.\.venv\Scripts\python.exe backend\manage.py migrate
.\.venv\Scripts\python.exe backend\manage.py seed
Set-Location frontend
npm.cmd ci
Set-Location ..
```

The configuration helper creates backend/.env exclusively and refuses to overwrite an existing file. It generates a local secret, enables debug and selects SQLite. Skip that helper if provisioning a PostgreSQL environment directly. The optional seed uses get_or_create with stable SKUs. It creates nine categories and fifteen products without manufacturing reviews or completed sales. The sample art uses SVG viewports into the supplied screenshot in frontend/public/catalog.png. Replace it with licensed, high-resolution assets before publication. Images uploaded to a product override the sample. The newsletter and contact form persist submissions for staff follow-up. Outbound email campaigns are outside the application.

## PostgreSQL and environment

Use backend/.env.example as a template. Supply a random SECRET_KEY and keep the file private. Set DATABASE=postgres, PGDATABASE, PGUSER, PGPASSWORD, PGHOST and PGPORT. Use an existing database owned by a dedicated application role or create a local development instance with Docker Desktop and the included Compose file. The database is bound to loopback with a named volume. Docker reads initialization credentials only when the data directory is first created. For a managed database configure TLS verification via the provider's libpq settings.

```powershell
docker compose --env-file backend/.env up -d database
docker compose --env-file backend/.env exec database pg_isready -U shopsphere
.\.venv\Scripts\python.exe backend\manage.py migrate
.\.venv\Scripts\python.exe backend\manage.py seed
```

Use DEBUG=1 only on local HTTP. Changing DATABASE selects a different database and leaves SQLite data in place. Migrate existing records separately with a verified backup. Recreate the administrator in a new database. Use a dedicated PostgreSQL test role with permission to create test databases for integration tests. SQLite lacks PostgreSQL row locks.

For deployment use DEBUG=0, HTTPS, explicit comma-separated ALLOWED_HOSTS and CORS_ORIGINS, a trusted reverse proxy, a production WSGI/ASGI server, static collection via manage.py collectstatic and SPA fallback for the built frontend/dist. Forward the original host and configure the HTTPS scheme at the trusted boundary. Serve uploaded files separately. Confirm domain-wide HTTPS coverage before opting into HSTS subdomains or preload. Configure request body limits, shared rate limiting, monitoring, backups and token cleanup. The SPA stores JWTs in sessionStorage. Protect against XSS with an audited CSP compatible with the checkout script. Logout blacklists refresh tokens. Existing access tokens expire after their short lifetime.

CLOUDINARY_URL is optional. When set, new uploads go to Cloudinary. Local storage uses backend/media. Images must be JPEG, PNG or WebP up to 5 MB and 16 MP. Pillow normalizes orientation, limits output to 1600 pixels and re-encodes JPEG.

## Checkout and operations

- INR prices include a ₹79 shipping fee below ₹999. The server recomputes totals, snapshots addresses and item prices, locks inventory on PostgreSQL, reserves stock and clears purchased cart rows transactionally. Buy now adds the selection to the current cart and opens its checkout.
- COD works locally. Use Pending → Confirmed → Processing → Shipped → Delivered. Marking COD delivered records collection. Customers can cancel before shipment while unpaid. Inventory returns once. Customers may submit or update one review per delivered product.
- Revenue counts payments marked Paid by order creation date. Best sellers rank delivered units with catalog order breaking ties. Trending ranks average reviews with recency breaking ties. Empty stores show no fictional customer endorsements.
- For [Razorpay Standard Checkout](https://razorpay.com/docs/payments/payment-gateway/web-integration/standard/integration-steps/) supply RAZORPAY_KEY_ID beginning with rzp_test_ and RAZORPAY_KEY_SECRET, enable automatic capture and restart Django. Configure the payment.captured [webhook](https://razorpay.com/docs/webhooks/validate-test/) at your public HTTPS /api/payments/webhook/ with a separate RAZORPAY_WEBHOOK_SECRET. Localhost is inaccessible to Razorpay. Live keys are disabled.
- Test success, decline, dismissal and retry. A failed or closed checkout leaves an unpaid order for retry or cancellation. Use Check payment to reconcile a missing callback. Confirmation requires a matching captured INR payment. Schedule manage.py expire_orders for stale unpaid online reservations. Investigate orders reported for manual review. Run manage.py flushexpiredtokens regularly.
- For paid orders before shipment process a **full** refund through the Razorpay dashboard, then choose Verify full refund. BuyNest checks the processed refund before restocking. A capture after cancellation triggers Refund required through the webhook. No second restock occurs. Partial refunds, post-delivery returns and automated refund initiation are unsupported.

## Code map

| Location | Responsibility |
| --- | --- |
| backend/config | Django settings, URLs, WSGI and ASGI |
| backend/store/models.py and migrations | User-linked catalog, basket and order records |
| backend/store/api.py | Authentication, addresses, catalog, cart, wishlist and reviews |
| backend/store/orders.py and webhook.py | Checkout, fulfillment, payments and analytics |
| backend/store/storage.py and admin.py | Media handling and back-office forms |
| backend/store/management/commands | Catalog seed and reservation expiry |
| frontend/src/main.tsx and api.ts | Router, shell, JWT refresh and query cache |
| frontend/src/catalog.tsx, account.tsx and dashboard.tsx | Customer and staff journeys |
| frontend/src/components, ui.tsx and style.css | Shared controls, artwork and layout |
| [API.md](API.md) | Routes, request fields and model relationships |

## Verification

```powershell
.\.venv\Scripts\python.exe backend\manage.py check
.\.venv\Scripts\python.exe backend\manage.py makemigrations --check --dry-run
.\.venv\Scripts\python.exe backend\manage.py test store --top-level-directory backend
npm.cmd exec --yes --package=newman -- newman run BuyNest.postman_collection.json
Set-Location frontend
npm.cmd run build
npm.cmd test
```

The collection requires Django on port 8000. Import it into Postman or use Newman. Playwright uses installed Chrome, a randomly generated test password, in-memory SQLite, and separate loopback ports 8012 and 5182. The isolated test server never needs a real payment key. Screenshots land in frontend/test-results. Tests use a mocked Razorpay service. PostgreSQL concurrency, Docker startup, Cloudinary and a real Razorpay test transaction still require environment-specific verification.
