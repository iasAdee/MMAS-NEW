"""Security, RBAC, scrypt hashing, HMAC Bearer tokens, and validation helpers."""

from __future__ import annotations

import base64
import datetime as dt
import hashlib
import hmac
import json
import os
import re
import secrets
import time
from typing import Any

TOKEN_SECRET = (os.environ.get("SESSION_SECRET") or secrets.token_hex(32)).encode("utf-8")
TOKEN_TTL_SECONDS = 12 * 60 * 60

ROLE_LABELS: dict[str, str] = {
    "station_in_charge": "Station in-charge (SI)",
    "cook": "Cook / Sepoy",
    "committee": "Committee member",
    "accounts": "Account Officer",
    "hq": "HQ Officer (DC)",
    "auditor": "Audit Inspector (MIS Officer)",
    "mess_member": "Any mess member",
}

ROLE_ALLOWED_VIEWS: dict[str, list[str]] = {
    "station_in_charge": ["today", "attendance", "purchases", "ration", "meals", "menu", "station_report", "feedback", "sync"],
    "cook": ["today", "meals", "menu", "feedback", "sync"],
    "committee": ["today", "committee", "ration", "feedback", "sync"],
    "accounts": ["today", "funds", "reports", "sync"],
    "hq": ["today", "hq_overview", "menu", "station_report", "audit", "reports", "purchases", "sync"],
    "auditor": ["today", "hq_overview", "station_report", "audit", "reports", "sync"],
    "mess_member": ["feedback"],
}


def hash_secret(plain: str) -> str:
    salt = secrets.token_hex(16)
    derived = hashlib.scrypt(plain.encode("utf-8"), salt=salt.encode("utf-8"), n=16384, r=8, p=1, dklen=32)
    return f"{salt}:{derived.hex()}"


def verify_secret(plain: str, stored: str) -> bool:
    try:
        salt, key_hex = stored.split(":", 1)
        derived = hashlib.scrypt(plain.encode("utf-8"), salt=salt.encode("utf-8"), n=16384, r=8, p=1, dklen=32)
        return hmac.compare_digest(derived.hex(), key_hex)
    except Exception:
        return False


def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).decode("ascii").rstrip("=")


def _b64url_decode(data: str) -> bytes:
    pad = "=" * ((4 - len(data) % 4) % 4)
    return base64.urlsafe_b64decode(data + pad)


def sign_token(payload: dict[str, Any]) -> str:
    now = int(time.time())
    full = {**payload, "iat": now, "exp": now + TOKEN_TTL_SECONDS}
    encoded = _b64url_encode(json.dumps(full, separators=(",", ":")).encode("utf-8"))
    sig = hmac.new(TOKEN_SECRET, encoded.encode("ascii"), hashlib.sha256).digest()
    return f"{encoded}.{_b64url_encode(sig)}"


def verify_token(token: str) -> dict[str, Any] | None:
    if not token or "." not in token:
        return None
    try:
        encoded, sig_b64 = token.split(".", 1)
        expected = hmac.new(TOKEN_SECRET, encoded.encode("ascii"), hashlib.sha256).digest()
        if not hmac.compare_digest(_b64url_encode(expected), sig_b64):
            return None
        payload = json.loads(_b64url_decode(encoded).decode("utf-8"))
        if int(payload.get("exp", 0)) < int(time.time()):
            return None
        if payload.get("role") not in ROLE_LABELS:
            return None
        return payload
    except Exception:
        return None


def is_same_person(a: str | None, b: str | None) -> bool:
    if not a or not b:
        return False
    return a.strip().lower() == b.strip().lower()


def sha256_hex(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def csv_cell(value: Any) -> str:
    raw = "" if value is None else str(value)
    stripped = raw.lstrip()
    if stripped and stripped[0] in ("=", "+", "-", "@", "\t", "\r"):
        raw = "'" + raw
    return '"' + raw.replace('"', '""') + '"'


def is_safe_date(value: Any) -> bool:
    return isinstance(value, str) and bool(re.match(r"^\d{4}-\d{2}-\d{2}$", value))


def sanitize_str(value: Any, max_len: int = 250) -> str:
    if not isinstance(value, str):
        return ""
    return value.strip()[:max_len]


def is_valid_phone(phone: str) -> bool:
    digits = re.sub(r"\D", "", phone or "")
    return 10 <= len(digits) <= 15


def today_iso() -> str:
    return "2026-12-29"


def current_week_monday_iso() -> str:
    return "2026-12-28"


def previous_week_monday_iso() -> str:
    return "2026-12-21"


def week_monday_iso() -> str:
    """Default reporting week (latest fully completed week with data)."""
    return "2026-12-21"


def snap_to_monday(date_str: str | None) -> str:
    if not date_str or not is_safe_date(date_str):
        return week_monday_iso()
    try:
        d = dt.date.fromisoformat(date_str)
        return (d - dt.timedelta(days=d.weekday())).isoformat()
    except Exception:
        return week_monday_iso()


def add_days(date_str: str, days: int) -> str:
    d = dt.date.fromisoformat(date_str)
    return (d + dt.timedelta(days=days)).isoformat()


def now_utc_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
