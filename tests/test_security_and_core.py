import json
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
BOT_DIR = ROOT / "bot"
WEB_DIR = ROOT / "website"
sys.path.insert(0, str(BOT_DIR))

from db import Database
from security import (
    derive_webhook_secret,
    escape_html,
    generate_recovery_code,
    is_admin,
    normalize_recovery_code,
    sanitize_user_text,
    sha256_bytes,
    sign_book_token,
    verify_book_token,
)


# ============================================================
# 1. CRYPTOGRAPHIC HMAC TOKEN SECURITY + CROSS-LANGUAGE INTEROP
# ============================================================
def test_hmac_token_valid_tamper_and_expiry():
    secret = "SuperStrongNutriLifeSecretKey_2026_!@#"
    tok = sign_book_token(123456, secret, ttl_seconds=3600)
    payload = verify_book_token(tok, secret)
    assert payload is not None
    assert payload["uid"] == 123456

    # Wrong secret must fail
    assert verify_book_token(tok, "WrongSecretKeyThatIsLongEnough123456") is None

    # Tampered payload must fail
    p_b64, sig_b64 = tok.split(".")
    tampered = p_b64[:-1] + ("A" if p_b64[-1] != "A" else "B") + "." + sig_b64
    assert verify_book_token(tampered, secret) is None

    # Tampered signature must fail
    tampered_sig = p_b64 + "." + sig_b64[:-1] + ("A" if sig_b64[-1] != "A" else "B")
    assert verify_book_token(tampered_sig, secret) is None

    # Expired token must fail
    expired = sign_book_token(123456, secret, ttl_seconds=-10)
    assert verify_book_token(expired, secret) is None

    # Weak short secret must be rejected
    with pytest.raises(ValueError):
        sign_book_token(123, "short")


def test_python_to_nodejs_token_and_api_security():
    secret = "CrossLangVerificationSecret_NutriLife_2026"
    valid_token = sign_book_token(777888, secret, ttl_seconds=3600)
    expired_token = sign_book_token(777888, secret, ttl_seconds=-5)
    forged_token = valid_token[:-2] + "ZZ"

    node_script = WEB_DIR.parent / "tests" / "test_api_security.mjs"
    proc = subprocess.run(
        ["node", str(node_script), secret, valid_token, expired_token, forged_token],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, f"Node security tests failed:\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"


# ============================================================
# 2. STATIC FRONTEND SECURITY AUDIT (XSS / SECRETS / DATA LEAKS)
# ============================================================
def test_frontend_no_xss_sinks_or_leaked_secrets():
    for rel in ("index.html", "app.js", "veg3d.js", "config.js"):
        content = (WEB_DIR / rel).read_text(encoding="utf-8")
        assert ".innerHTML" not in content, f"Dangerous innerHTML found in {rel}"
        assert "document.write" not in content, f"Dangerous document.write found in {rel}"
        assert "eval(" not in content, f"Dangerous eval() found in {rel}"
        assert "AIza" not in content, f"Possible leaked Google API key in {rel}"
        assert "gsk_" not in content, f"Possible leaked Groq API key in {rel}"

    # Verify NO login or registration forms exist on the website
    html_src = (WEB_DIR / "index.html").read_text(encoding="utf-8").lower()
    assert 'type="password"' not in html_src, "Password/login input should not exist on website"
    assert "регистрац" not in html_src, "Registration UI should not exist on website"


def test_public_catalog_does_not_leak_paid_recipes():
    pub = json.loads((WEB_DIR / "data" / "public_catalog.json").read_text(encoding="utf-8"))
    assert len(pub["days"]) == 21
    assert "insulin_guide" not in pub, "Paid insulin guide leaked into public catalog!"
    assert len(pub["rules"]["ru"]) <= 3, "All paid golden rules leaked into public catalog!"
    for d in pub["days"]:
        if d["day"] >= 3:
            assert d["ru"]["content"] == "", f"Day {d['day']} RU paid recipe leaked!"
            assert d["kz"]["content"] == "", f"Day {d['day']} KZ paid recipe leaked!"
        else:
            assert len(d["ru"]["content"]) > 50, f"Demo day {d['day']} RU missing!"
            assert len(d["kz"]["content"]) > 50, f"Demo day {d['day']} KZ missing!"


# ============================================================
# 3. SQL INJECTION, PRIVILEGE ESCALATION, RECOVERY & ANONYMITY
# ============================================================
def test_sqli_resistance_and_order_lifecycle():
    with tempfile.TemporaryDirectory() as tmp:
        db = Database(Path(tmp) / "test.db", pepper="test-pepper-123456")
        sqli = "'; DROP TABLE users; --"
        u = db.upsert_user(1001, username=sqli, full_name="<script>alert(1)</script>")
        assert u["user_id"] == 1001
        assert not db.has_access(1001)

        # Create order & verify duplicate receipt detection
        rhash = sha256_bytes(b"fake-kaspi-receipt-png-bytes")
        oid = db.create_order(1001, 4990, "file_abc", "photo", rhash, "ok")
        assert db.is_duplicate_receipt(rhash) is None  # not approved yet

        # Approve -> grants access + recovery code
        db.set_order_status(oid, "approved")
        code = db.grant_access(1001)
        assert db.has_access(1001)
        assert re.match(r"^NL-[2-9A-HJ-NP-Z]{4}-[2-9A-HJ-NP-Z]{4}$", code)
        assert db.is_duplicate_receipt(rhash)["id"] == oid

        # Admin Undo / Revoke must remove access immediately
        db.set_order_status(oid, "revoked")
        db.revoke_access(1001)
        assert not db.has_access(1001)

        # Admin Re-approve must restore access cleanly
        db.set_order_status(oid, "approved")
        code2 = db.grant_access(1001)
        assert db.has_access(1001)
        assert code2 == code

        # SQLi attempt via recovery code must fail without breaking DB
        ok, _, _ = db.transfer_access_by_code("' OR '1'='1", 9999)
        assert not ok
        assert not db.has_access(9999)


def test_recovery_code_single_owner_transfer_and_rotation():
    with tempfile.TemporaryDirectory() as tmp:
        db = Database(Path(tmp) / "test.db", pepper="pepper-xyz-123456")
        db.upsert_user(2001, "old_user", "Old User")
        code = db.grant_access(2001)

        # Transfer to new Telegram account 2002
        ok, old_uid, new_code = db.transfer_access_by_code(code, 2002, "new_user", "New User")
        assert ok is True
        assert old_uid == 2001
        assert new_code != code
        assert db.has_access(2002) is True
        assert db.has_access(2001) is False  # Anti-piracy: old account revoked!

        # Replaying old code on a 3rd account MUST FAIL
        ok2, _, _ = db.transfer_access_by_code(code, 2003, "pirate", "Pirate")
        assert ok2 is False
        assert db.has_access(2003) is False


def test_anonymous_support_and_refund_flow():
    with tempfile.TemporaryDirectory() as tmp:
        db = Database(Path(tmp) / "test.db", pepper="pepper-xyz-123456")
        db.upsert_user(3001, "secret_buyer", "Secret Name")
        db.grant_access(3001)

        tkt = db.get_or_create_open_ticket(3001, "support")
        assert tkt["identity_revealed"] == 0  # Strictly anonymous by default!
        db.add_ticket_message(tkt["id"], "client", "Здравствуйте, есть вопрос")

        # Only after explicit Admin reveal does identity become visible
        info = db.reveal_ticket_identity(tkt["id"])
        assert info["identity_revealed"] == 1
        assert info["username"] == "secret_buyer"

        # Refund ticket + revocation
        rf = db.create_refund_ticket(3001, "Не подошел график", "+7 777 111 22 33")
        assert rf["ticket_type"] == "refund"
        assert rf["identity_revealed"] == 0
        db.set_ticket_status(rf["id"], "refunded")
        db.revoke_access(3001)
        assert not db.has_access(3001)


def test_backup_and_restore_disaster_recovery():
    with tempfile.TemporaryDirectory() as tmp:
        db1 = Database(Path(tmp) / "orig.db", pepper="pepper-xyz-123456")
        db1.upsert_user(4001, "buyer1", "Buyer One", lang="kz")
        code = db1.grant_access(4001)
        db1.create_order(4001, 4990, "f1", "photo", "hash1")
        snapshot = db1.export_backup_json()

        # Simulate wiped server disk -> fresh empty DB -> restore
        db2 = Database(Path(tmp) / "restored.db", pepper="pepper-xyz-123456")
        assert not db2.has_access(4001)
        res = db2.import_backup_json(snapshot)
        assert res["users"] == 1
        assert res["orders"] == 1
        assert db2.has_access(4001) is True
        assert db2.get_user(4001)["recovery_code"] == code


def test_admin_authz_and_html_sanitization():
    admins = (111111, 222222)
    assert is_admin(111111, admins) is True
    assert is_admin(999999, admins) is False
    assert escape_html("<img src=x onerror=alert(1)>") == "&lt;img src=x onerror=alert(1)&gt;"
    assert "\x00" not in sanitize_user_text("hello\x00world")
    assert normalize_recovery_code("nl 7k4p 9m2x") == "NL-7K4P-9M2X"


def test_admin_gift_code_single_use_and_webhook_secret():
    with tempfile.TemporaryDirectory() as tmp:
        db = Database(Path(tmp) / "gift.db", pepper="pepper-xyz-123456")
        code = db.create_gift_code(admin_id=5423700812, note="Алуа")
        assert re.match(r"^NL-[2-9A-HJ-NP-Z]{4}-[2-9A-HJ-NP-Z]{4}$", code)

        # First redemption succeeds
        ok, personal_code, note = db.redeem_gift_code(code, user_id=7001, username="alua", full_name="Алуа")
        assert ok is True
        assert note == "Алуа"
        assert db.has_access(7001) is True
        assert personal_code != ""

        # Second redemption (replay attack) MUST FAIL
        ok2, _, _ = db.redeem_gift_code(code, user_id=7002, username="pirate", full_name="Pirate")
        assert ok2 is False
        assert db.has_access(7002) is False

        # Webhook secret is deterministic & URL/header safe
        sec = derive_webhook_secret("9220713432:FAKE_TOKEN", "my_super_secret")
        assert len(sec) == 48
        assert re.match(r"^[0-9a-f]{48}$", sec)


def test_all_media_and_assets_present():
    # All 10 audio files + 2 PDFs + poster + 5 dish photos must exist!
    for i in range(1, 11):
        assert (BOT_DIR / "media" / "audio" / f"aud{i}.mpeg").exists()
    assert len(list((BOT_DIR / "media" / "pdfs").glob("*.pdf"))) == 2
    assert (BOT_DIR / "media" / "poster_nutrilife.png").exists()
    assert (WEB_DIR / "assets" / "images" / "poster_nutrilife.png").exists()
    for photo in (
        "dish_baked_veggies_egg.png",
        "dish_buckwheat_broth.png",
        "dish_salmon_salad.png",
        "dish_chickpea_avocado.png",
        "dish_syrniki_porridge.png",
    ):
        assert (WEB_DIR / "assets" / "images" / photo).exists()
