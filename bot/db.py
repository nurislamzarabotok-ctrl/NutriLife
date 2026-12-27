from contextlib import contextmanager
import json
import sqlite3
import time
from pathlib import Path
from typing import Any, Iterator, Optional

from security import generate_recovery_code, hash_recovery_code


class Database:
    def __init__(self, db_path: Path, pepper: str = "nutrilife"):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.pepper = pepper
        self._init_schema()

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute("PRAGMA journal_mode = WAL")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS users (
                    user_id INTEGER PRIMARY KEY,
                    username TEXT DEFAULT '',
                    full_name TEXT DEFAULT '',
                    lang TEXT DEFAULT 'ru',
                    has_access INTEGER DEFAULT 0,
                    recovery_code TEXT DEFAULT '',
                    recovery_hash TEXT DEFAULT '',
                    approved_at INTEGER DEFAULT 0,
                    created_at INTEGER NOT NULL
                );

                CREATE TABLE IF NOT EXISTS orders (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    status TEXT NOT NULL DEFAULT 'pending',
                    amount_kzt INTEGER NOT NULL DEFAULT 4990,
                    receipt_file_id TEXT NOT NULL,
                    receipt_type TEXT NOT NULL DEFAULT 'photo',
                    receipt_hash TEXT DEFAULT '',
                    ai_hint TEXT DEFAULT '',
                    admin_msg_id INTEGER DEFAULT 0,
                    created_at INTEGER NOT NULL,
                    updated_at INTEGER NOT NULL
                );

                CREATE TABLE IF NOT EXISTS tickets (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    ticket_type TEXT NOT NULL DEFAULT 'support',
                    status TEXT NOT NULL DEFAULT 'open',
                    identity_revealed INTEGER NOT NULL DEFAULT 0,
                    refund_phone TEXT DEFAULT '',
                    reason TEXT DEFAULT '',
                    created_at INTEGER NOT NULL,
                    updated_at INTEGER NOT NULL
                );

                CREATE TABLE IF NOT EXISTS ticket_messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    ticket_id INTEGER NOT NULL,
                    sender_role TEXT NOT NULL,
                    body TEXT NOT NULL,
                    created_at INTEGER NOT NULL,
                    FOREIGN KEY (ticket_id) REFERENCES tickets(id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS audio_cache (
                    track_id TEXT PRIMARY KEY,
                    file_id TEXT NOT NULL,
                    updated_at INTEGER NOT NULL
                );

                CREATE TABLE IF NOT EXISTS ai_usage (
                    user_id INTEGER NOT NULL,
                    day_key TEXT NOT NULL,
                    count INTEGER NOT NULL DEFAULT 0,
                    PRIMARY KEY (user_id, day_key)
                );

                CREATE TABLE IF NOT EXISTS gift_codes (
                    code_hash TEXT PRIMARY KEY,
                    code_plain TEXT NOT NULL,
                    note TEXT DEFAULT '',
                    created_by INTEGER NOT NULL DEFAULT 0,
                    used_by INTEGER NOT NULL DEFAULT 0,
                    created_at INTEGER NOT NULL,
                    used_at INTEGER NOT NULL DEFAULT 0
                );

                CREATE INDEX IF NOT EXISTS idx_orders_user ON orders(user_id);
                CREATE INDEX IF NOT EXISTS idx_orders_hash ON orders(receipt_hash);
                CREATE INDEX IF NOT EXISTS idx_tickets_user ON tickets(user_id);
                CREATE INDEX IF NOT EXISTS idx_users_recovery ON users(recovery_hash);
                """
            )

    # ---------------- USERS ----------------
    def upsert_user(self, user_id: int, username: str = "", full_name: str = "", lang: Optional[str] = None) -> dict:
        now = int(time.time())
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM users WHERE user_id = ?", (user_id,)).fetchone()
            if row:
                new_lang = lang if lang in ("ru", "kz") else row["lang"]
                conn.execute(
                    "UPDATE users SET username = ?, full_name = ?, lang = ? WHERE user_id = ?",
                    (username or "", full_name or "", new_lang, user_id),
                )
            else:
                conn.execute(
                    "INSERT INTO users (user_id, username, full_name, lang, created_at) VALUES (?, ?, ?, ?, ?)",
                    (user_id, username or "", full_name or "", lang if lang in ("ru", "kz") else "ru", now),
                )
            return dict(conn.execute("SELECT * FROM users WHERE user_id = ?", (user_id,)).fetchone())

    def get_user(self, user_id: int) -> Optional[dict]:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM users WHERE user_id = ?", (user_id,)).fetchone()
            return dict(row) if row else None

    def set_lang(self, user_id: int, lang: str) -> None:
        if lang not in ("ru", "kz"):
            return
        with self._connect() as conn:
            conn.execute("UPDATE users SET lang = ? WHERE user_id = ?", (lang, user_id))

    def has_access(self, user_id: int) -> bool:
        u = self.get_user(user_id)
        return bool(u and u["has_access"] == 1)

    def grant_access(self, user_id: int) -> str:
        """Grant permanent access and generate/preserve a unique cryptographic recovery code."""
        now = int(time.time())
        with self._connect() as conn:
            row = conn.execute("SELECT recovery_code FROM users WHERE user_id = ?", (user_id,)).fetchone()
            code = row["recovery_code"] if (row and row["recovery_code"]) else generate_recovery_code()
            code_hash = hash_recovery_code(code, self.pepper)
            if not row:
                conn.execute(
                    "INSERT INTO users (user_id, has_access, recovery_code, recovery_hash, approved_at, created_at) VALUES (?, 1, ?, ?, ?, ?)",
                    (user_id, code, code_hash, now, now),
                )
            else:
                conn.execute(
                    "UPDATE users SET has_access = 1, recovery_code = ?, recovery_hash = ?, approved_at = ? WHERE user_id = ?",
                    (code, code_hash, now, user_id),
                )
            return code

    def revoke_access(self, user_id: int) -> None:
        with self._connect() as conn:
            conn.execute("UPDATE users SET has_access = 0 WHERE user_id = ?", (user_id,))

    def transfer_access_by_code(self, code: str, new_user_id: int, username: str = "", full_name: str = "") -> tuple[bool, Optional[int], str]:
        """
        Restore/transfer purchased access to a new Telegram account using Recovery Code.
        Revokes old account access so 1 code = 1 active holder (anti-piracy).
        """
        code_hash = hash_recovery_code(code, self.pepper)
        now = int(time.time())
        with self._connect() as conn:
            owner = conn.execute(
                "SELECT * FROM users WHERE recovery_hash = ? AND has_access = 1", (code_hash,)
            ).fetchone()
            if not owner:
                return False, None, ""
            old_uid = int(owner["user_id"])
            if old_uid == new_user_id:
                return True, old_uid, owner["recovery_code"]

            # Rotate code on transfer for extra security
            new_code = generate_recovery_code()
            new_hash = hash_recovery_code(new_code, self.pepper)
            conn.execute(
                "UPDATE users SET has_access = 0, recovery_code = '', recovery_hash = '' WHERE user_id = ?",
                (old_uid,),
            )
            exists_new = conn.execute("SELECT user_id FROM users WHERE user_id = ?", (new_user_id,)).fetchone()
            if exists_new:
                conn.execute(
                    "UPDATE users SET username = ?, full_name = ?, has_access = 1, recovery_code = ?, recovery_hash = ?, approved_at = ? WHERE user_id = ?",
                    (username or "", full_name or "", new_code, new_hash, now, new_user_id),
                )
            else:
                conn.execute(
                    "INSERT INTO users (user_id, username, full_name, lang, has_access, recovery_code, recovery_hash, approved_at, created_at) VALUES (?, ?, ?, ?, 1, ?, ?, ?, ?)",
                    (new_user_id, username or "", full_name or "", owner["lang"], new_code, new_hash, now, now),
                )
            return True, old_uid, new_code

    # ---------------- ORDERS & RECEIPTS ----------------
    def is_duplicate_receipt(self, receipt_hash: str) -> Optional[dict]:
        if not receipt_hash:
            return None
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM orders WHERE receipt_hash = ? AND status = 'approved' LIMIT 1",
                (receipt_hash,),
            ).fetchone()
            return dict(row) if row else None

    def create_order(
        self,
        user_id: int,
        amount_kzt: int,
        receipt_file_id: str,
        receipt_type: str,
        receipt_hash: str,
        ai_hint: str = "",
    ) -> int:
        now = int(time.time())
        with self._connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO orders (user_id, status, amount_kzt, receipt_file_id, receipt_type, receipt_hash, ai_hint, created_at, updated_at)
                VALUES (?, 'pending', ?, ?, ?, ?, ?, ?, ?)
                """,
                (user_id, amount_kzt, receipt_file_id, receipt_type, receipt_hash, ai_hint, now, now),
            )
            return int(cur.lastrowid)

    def get_order(self, order_id: int) -> Optional[dict]:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
            return dict(row) if row else None

    def set_order_status(self, order_id: int, status: str) -> None:
        now = int(time.time())
        with self._connect() as conn:
            conn.execute("UPDATE orders SET status = ?, updated_at = ? WHERE id = ?", (status, now, order_id))

    def list_recent_orders(self, limit: int = 12) -> list[dict]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT o.*, u.has_access, u.lang FROM orders o
                LEFT JOIN users u ON u.user_id = o.user_id
                ORDER BY o.id DESC LIMIT ?
                """,
                (limit,),
            ).fetchall()
            return [dict(r) for r in rows]

    # ---------------- ANONYMOUS SUPPORT & REFUND TICKETS ----------------
    def get_or_create_open_ticket(self, user_id: int, ticket_type: str = "support") -> dict:
        now = int(time.time())
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM tickets WHERE user_id = ? AND status = 'open' AND ticket_type = ? ORDER BY id DESC LIMIT 1",
                (user_id, ticket_type),
            ).fetchone()
            if row:
                return dict(row)
            cur = conn.execute(
                "INSERT INTO tickets (user_id, ticket_type, status, created_at, updated_at) VALUES (?, ?, 'open', ?, ?)",
                (user_id, ticket_type, now, now),
            )
            return dict(conn.execute("SELECT * FROM tickets WHERE id = ?", (cur.lastrowid,)).fetchone())

    def create_refund_ticket(self, user_id: int, reason: str, refund_phone: str) -> dict:
        now = int(time.time())
        with self._connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO tickets (user_id, ticket_type, status, refund_phone, reason, created_at, updated_at)
                VALUES (?, 'refund', 'open', ?, ?, ?, ?)
                """,
                (user_id, refund_phone, reason, now, now),
            )
            return dict(conn.execute("SELECT * FROM tickets WHERE id = ?", (cur.lastrowid,)).fetchone())

    def get_ticket(self, ticket_id: int) -> Optional[dict]:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM tickets WHERE id = ?", (ticket_id,)).fetchone()
            return dict(row) if row else None

    def add_ticket_message(self, ticket_id: int, sender_role: str, body: str) -> None:
        now = int(time.time())
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO ticket_messages (ticket_id, sender_role, body, created_at) VALUES (?, ?, ?, ?)",
                (ticket_id, sender_role, body, now),
            )
            conn.execute("UPDATE tickets SET updated_at = ? WHERE id = ?", (now, ticket_id))

    def reveal_ticket_identity(self, ticket_id: int) -> Optional[dict]:
        with self._connect() as conn:
            conn.execute("UPDATE tickets SET identity_revealed = 1 WHERE id = ?", (ticket_id,))
            row = conn.execute(
                "SELECT t.*, u.username, u.full_name FROM tickets t JOIN users u ON u.user_id = t.user_id WHERE t.id = ?",
                (ticket_id,),
            ).fetchone()
            return dict(row) if row else None

    def set_ticket_status(self, ticket_id: int, status: str) -> None:
        now = int(time.time())
        with self._connect() as conn:
            conn.execute("UPDATE tickets SET status = ?, updated_at = ? WHERE id = ?", (status, now, ticket_id))

    def list_open_tickets(self, limit: int = 12) -> list[dict]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM tickets WHERE status = 'open' ORDER BY updated_at DESC LIMIT ?",
                (limit,),
            ).fetchall()
            return [dict(r) for r in rows]

    # ---------------- AUDIO CACHE & AI QUOTA ----------------
    def get_audio_file_id(self, track_id: str) -> Optional[str]:
        with self._connect() as conn:
            row = conn.execute("SELECT file_id FROM audio_cache WHERE track_id = ?", (track_id,)).fetchone()
            return row["file_id"] if row else None

    def set_audio_file_id(self, track_id: str, file_id: str) -> None:
        now = int(time.time())
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO audio_cache (track_id, file_id, updated_at) VALUES (?, ?, ?) "
                "ON CONFLICT(track_id) DO UPDATE SET file_id = excluded.file_id, updated_at = excluded.updated_at",
                (track_id, file_id, now),
            )

    def consume_ai_quota(self, user_id: int, limit: int) -> tuple[bool, int]:
        day_key = time.strftime("%Y-%m-%d", time.gmtime())
        with self._connect() as conn:
            row = conn.execute(
                "SELECT count FROM ai_usage WHERE user_id = ? AND day_key = ?", (user_id, day_key)
            ).fetchone()
            current = int(row["count"]) if row else 0
            if current >= limit:
                return False, 0
            conn.execute(
                "INSERT INTO ai_usage (user_id, day_key, count) VALUES (?, ?, 1) "
                "ON CONFLICT(user_id, day_key) DO UPDATE SET count = count + 1",
                (user_id, day_key),
            )
            return True, limit - (current + 1)

    # ---------------- ONE-CLICK ADMIN GIFT / MANUAL ACCESS CODES ----------------
    def create_gift_code(self, admin_id: int, note: str = "") -> str:
        """Create a single-use activation code so Admin can grant instant access (e.g. paid offline/while sleeping)."""
        code = generate_recovery_code()
        code_hash = hash_recovery_code(code, self.pepper)
        now = int(time.time())
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO gift_codes (code_hash, code_plain, note, created_by, used_by, created_at, used_at) "
                "VALUES (?, ?, ?, ?, 0, ?, 0)",
                (code_hash, code, note[:120], int(admin_id), now),
            )
        return code

    def redeem_gift_code(self, code: str, user_id: int, username: str = "", full_name: str = "") -> tuple[bool, str, str]:
        """Redeem a single-use admin gift code; returns (ok, personal_recovery_code, note)."""
        code_hash = hash_recovery_code(code, self.pepper)
        now = int(time.time())
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM gift_codes WHERE code_hash = ? AND used_by = 0", (code_hash,)
            ).fetchone()
            if not row:
                return False, "", ""
            note = str(row["note"] or "")
            conn.execute(
                "UPDATE gift_codes SET used_by = ?, used_at = ? WHERE code_hash = ?",
                (int(user_id), now, code_hash),
            )
            exists = conn.execute("SELECT user_id, recovery_code FROM users WHERE user_id = ?", (user_id,)).fetchone()
            personal_code = (
                exists["recovery_code"] if (exists and exists["recovery_code"]) else generate_recovery_code()
            )
            personal_hash = hash_recovery_code(personal_code, self.pepper)
            if exists:
                conn.execute(
                    "UPDATE users SET username = ?, full_name = ?, has_access = 1, recovery_code = ?, recovery_hash = ?, approved_at = ? WHERE user_id = ?",
                    (username or "", full_name or "", personal_code, personal_hash, now, user_id),
                )
            else:
                conn.execute(
                    "INSERT INTO users (user_id, username, full_name, lang, has_access, recovery_code, recovery_hash, approved_at, created_at) "
                    "VALUES (?, ?, ?, 'ru', 1, ?, ?, ?, ?)",
                    (user_id, username or "", full_name or "", personal_code, personal_hash, now, now),
                )
            return True, personal_code, note

    # ---------------- STATS & BACKUP / RESTORE ----------------
    def get_stats(self) -> dict:
        with self._connect() as conn:
            total_users = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
            paid_users = conn.execute("SELECT COUNT(*) FROM users WHERE has_access = 1").fetchone()[0]
            pending_orders = conn.execute("SELECT COUNT(*) FROM orders WHERE status = 'pending'").fetchone()[0]
            open_tickets = conn.execute("SELECT COUNT(*) FROM tickets WHERE status = 'open'").fetchone()[0]
            return {
                "total_users": total_users,
                "paid_users": paid_users,
                "pending_orders": pending_orders,
                "open_tickets": open_tickets,
            }

    def export_backup_json(self) -> str:
        with self._connect() as conn:
            data: dict[str, Any] = {
                "exported_at": int(time.time()),
                "users": [dict(r) for r in conn.execute("SELECT * FROM users").fetchall()],
                "orders": [dict(r) for r in conn.execute("SELECT * FROM orders").fetchall()],
                "tickets": [dict(r) for r in conn.execute("SELECT * FROM tickets").fetchall()],
                "gift_codes": [dict(r) for r in conn.execute("SELECT * FROM gift_codes").fetchall()],
            }
        return json.dumps(data, ensure_ascii=False, indent=2)

    def import_backup_json(self, raw_json: str) -> dict:
        payload = json.loads(raw_json)
        restored_users = 0
        restored_orders = 0
        with self._connect() as conn:
            for u in payload.get("users", []):
                conn.execute(
                    """
                    INSERT INTO users (user_id, username, full_name, lang, has_access, recovery_code, recovery_hash, approved_at, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(user_id) DO UPDATE SET
                        has_access = excluded.has_access,
                        recovery_code = excluded.recovery_code,
                        recovery_hash = excluded.recovery_hash,
                        approved_at = excluded.approved_at
                    """,
                    (
                        int(u["user_id"]),
                        str(u.get("username", "")),
                        str(u.get("full_name", "")),
                        str(u.get("lang", "ru")),
                        int(u.get("has_access", 0)),
                        str(u.get("recovery_code", "")),
                        str(u.get("recovery_hash", "")),
                        int(u.get("approved_at", 0)),
                        int(u.get("created_at", int(time.time()))),
                    ),
                )
                restored_users += 1
            for o in payload.get("orders", []):
                conn.execute(
                    """
                    INSERT OR IGNORE INTO orders (id, user_id, status, amount_kzt, receipt_file_id, receipt_type, receipt_hash, ai_hint, admin_msg_id, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        int(o["id"]),
                        int(o["user_id"]),
                        str(o.get("status", "pending")),
                        int(o.get("amount_kzt", 4990)),
                        str(o.get("receipt_file_id", "")),
                        str(o.get("receipt_type", "photo")),
                        str(o.get("receipt_hash", "")),
                        str(o.get("ai_hint", "")),
                        int(o.get("admin_msg_id", 0)),
                        int(o.get("created_at", int(time.time()))),
                        int(o.get("updated_at", int(time.time()))),
                    ),
                )
                restored_orders += 1
            for g in payload.get("gift_codes", []):
                conn.execute(
                    """
                    INSERT OR IGNORE INTO gift_codes (code_hash, code_plain, note, created_by, used_by, created_at, used_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        str(g["code_hash"]),
                        str(g.get("code_plain", "")),
                        str(g.get("note", "")),
                        int(g.get("created_by", 0)),
                        int(g.get("used_by", 0)),
                        int(g.get("created_at", int(time.time()))),
                        int(g.get("used_at", 0)),
                    ),
                )
        return {"users": restored_users, "orders": restored_orders}
