"""Run once before manage.py on a new development checkout."""

from pathlib import Path
from secrets import token_urlsafe

base = Path(__file__).resolve().parent
template = (base / ".env.example").read_text(encoding="utf-8-sig")
with (base / ".env").open("x", encoding="utf-8") as out:
    out.write(
        template.replace("SECRET_KEY=", "SECRET_KEY=" + token_urlsafe(64))
        .replace("DEBUG=0", "DEBUG=1")
        .replace("DATABASE=postgres", "DATABASE=sqlite")
    )
