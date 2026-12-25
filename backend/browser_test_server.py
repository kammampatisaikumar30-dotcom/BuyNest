"""Isolated in-memory database for Playwright only."""

import os

import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
from django.conf import settings

settings.DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": "file:browser?mode=memory&cache=shared",
        "OPTIONS": {"uri": True},
    }
}
settings.DEBUG = True
settings.SECURE_SSL_REDIRECT = False
os.environ["RAZORPAY_KEY_ID"] = ""
os.environ["CLOUDINARY_URL"] = ""
django.setup()
from django.contrib.auth.models import User
from django.core.management import call_command

call_command("migrate", verbosity=0)
call_command("seed")
User.objects.create_superuser(
    "staff@example.org", "staff@example.org", os.environ["BROWSER_PASSWORD"]
)
call_command("runserver", "127.0.0.1:8012", use_reloader=False, use_threading=False)
