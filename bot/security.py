import base64
import hashlib
import hmac
import html
import json
import re
import secrets
import time
from typing import Optional

# Unambiguous Crockford-style alphabet (no 0/O, 1/I/L confusion)
RECOVERY_ALPHABET = "23456789ABCDEFGHJKMNPQRSTUVWXYZ"


def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64url_decode(data: str) -> bytes:
    pad = "=" * ((4 - len(data) % 4) % 4)
    return base64.urlsafe_b64decode(data + pad)


def sign_book_token(uid: int, secret: str, ttl_seconds: int = 86400, version: int = 1) -> str:
    """
    Create HMAC-SHA256 signed token compatible with website/api/_security.js.
    Format: base64url(payload_json).base64url(hmac_sha256)
    """
    if not secret or len(secret) < 16:
        raise ValueError("BOOK_TOKEN_SECRET must be at least 16 characters")
    payload = {
        "uid": int(uid),
        "exp": int(time.time()) + int(ttl_seconds),
        "ver": int(version),
    }
    payload_bytes = json.dumps(payload, separators=(",", ":")).encode("utf-8")
    payload_b64 = _b64url_encode(payload_bytes)
    sig = hmac.new(secret.encode("utf-8"), payload_b64.encode("ascii"), hashlib.sha256).digest()
    sig_b64 = _b64url_encode(sig)
    return f"{payload_b64}.{sig_b64}"


def verify_book_token(token: str, secret: str) -> Optional[dict]:
    if not token or not secret or len(secret) < 16:
        return None
    parts = token.strip().split(".")
    if len(parts) != 2:
        return None
    payload_b64, sig_b64 = parts
    expected = _b64url_encode(
        hmac.new(secret.encode("utf-8"), payload_b64.encode("ascii"), hashlib.sha256).digest()
    )
    if not hmac.compare_digest(sig_b64, expected):
        return None
    try:
        payload = json.loads(_b64url_decode(payload_b64).decode("utf-8"))
        if not isinstance(payload, dict):
            return None
        if int(payload.get("exp", 0)) < int(time.time()):
            return None
        if not isinstance(payload.get("uid"), int):
            return None
        return payload
    except Exception:
        return None


def generate_recovery_code() -> str:
    """Generate a human-friendly cryptographic recovery code like NL-7K4P-9M2X."""
    p1 = "".join(secrets.choice(RECOVERY_ALPHABET) for _ in range(4))
    p2 = "".join(secrets.choice(RECOVERY_ALPHABET) for _ in range(4))
    return f"NL-{p1}-{p2}"


def normalize_recovery_code(raw: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9]", "", (raw or "").upper())
    if len(cleaned) == 10 and cleaned.startswith("NL"):
        return f"NL-{cleaned[2:6]}-{cleaned[6:10]}"
    return ""


def hash_recovery_code(code: str, pepper: str = "") -> str:
    norm = normalize_recovery_code(code)
    return hashlib.sha256(f"{pepper}:{norm}".encode("utf-8")).hexdigest()


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sanitize_user_text(text: str, max_len: int = 800) -> str:
    if not text:
        return ""
    cleaned = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", str(text)).strip()
    return cleaned[:max_len]


def escape_html(text: str) -> str:
    return html.escape(str(text or ""), quote=True)


def is_admin(user_id: int, admin_ids: tuple[int, ...]) -> bool:
    return int(user_id) in admin_ids


def derive_webhook_secret(bot_token: str, app_secret: str = "") -> str:
    """Derive a URL/header-safe cryptographic secret for Telegram X-Telegram-Bot-Api-Secret-Token."""
    key = (app_secret or bot_token or "nutrilife-webhook").encode("utf-8")
    digest = hmac.new(key, f"tg-webhook:{bot_token}".encode("utf-8"), hashlib.sha256).hexdigest()
    return digest[:48]
