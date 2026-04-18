from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse
import hashlib
import hmac
import json
import os
import re
import sqlite3
import time
import uuid


ROOT = Path(__file__).resolve().parent
DATA_DIR = Path(os.environ.get("DATA_DIR", ROOT / "data"))
DATABASE_FILE = DATA_DIR / "omar_smadi.db"
LEGACY_BOOKINGS_FILE = DATA_DIR / "bookings.json"
HOST = os.environ.get("HOST", "0.0.0.0" if os.environ.get("PORT") else "127.0.0.1")
PORT = int(os.environ.get("PORT", "8000"))
ADMIN_PASSWORD = os.environ.get("OMAR_ADMIN_PASSWORD", "OmarSecure2026!")
SESSION_COOKIE = "omar_admin_session"
SESSION_MAX_AGE = 60 * 60 * 8


def connect_db():
    DATA_DIR.mkdir(exist_ok=True)
    connection = sqlite3.connect(DATABASE_FILE)
    connection.row_factory = sqlite3.Row
    return connection


def init_database():
    with connect_db() as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS bookings (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                email TEXT NOT NULL,
                phone TEXT,
                goal TEXT NOT NULL,
                program TEXT NOT NULL,
                message TEXT,
                created_at TEXT NOT NULL
            )
            """
        )
        connection.execute(
            "CREATE INDEX IF NOT EXISTS idx_bookings_created_at ON bookings(created_at DESC)"
        )
        connection.execute(
            "CREATE INDEX IF NOT EXISTS idx_bookings_goal ON bookings(goal)"
        )


def migrate_legacy_json():
    if not LEGACY_BOOKINGS_FILE.exists():
        return

    try:
        legacy_bookings = json.loads(LEGACY_BOOKINGS_FILE.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return

    if not isinstance(legacy_bookings, list) or not legacy_bookings:
        return

    with connect_db() as connection:
        for booking in legacy_bookings:
            connection.execute(
                """
                INSERT OR IGNORE INTO bookings
                (id, name, email, phone, goal, program, message, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    booking.get("id") or f"OS-{uuid.uuid4().hex[:8].upper()}",
                    booking.get("name") or "",
                    booking.get("email") or "",
                    booking.get("phone") or "",
                    booking.get("goal") or "",
                    booking.get("program") or "Not sure yet",
                    booking.get("message") or "",
                    booking.get("createdAt") or booking.get("created_at") or current_timestamp(),
                ),
            )


def current_timestamp():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def row_to_booking(row):
    return {
        "id": row["id"],
        "name": row["name"],
        "email": row["email"],
        "phone": row["phone"],
        "goal": row["goal"],
        "program": row["program"],
        "message": row["message"],
        "createdAt": row["created_at"],
    }


def read_bookings():
    with connect_db() as connection:
        rows = connection.execute(
            """
            SELECT id, name, email, phone, goal, program, message, created_at
            FROM bookings
            ORDER BY created_at DESC
            """
        ).fetchall()
    return [row_to_booking(row) for row in rows]


def save_booking(booking):
    with connect_db() as connection:
        connection.execute(
            """
            INSERT INTO bookings (id, name, email, phone, goal, program, message, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                booking["id"],
                booking["name"],
                booking["email"],
                booking["phone"],
                booking["goal"],
                booking["program"],
                booking["message"],
                booking["createdAt"],
            ),
        )


def booking_stats():
    with connect_db() as connection:
        total = connection.execute("SELECT COUNT(*) AS count FROM bookings").fetchone()["count"]
        by_goal = connection.execute(
            "SELECT goal, COUNT(*) AS count FROM bookings GROUP BY goal ORDER BY count DESC, goal ASC"
        ).fetchall()
    return {
        "total": total,
        "byGoal": [{"goal": row["goal"], "count": row["count"]} for row in by_goal],
    }


def clean_text(value, limit=600):
    value = str(value or "").strip()
    value = re.sub(r"\s+", " ", value)
    return value[:limit]


def make_session_token():
    timestamp = str(int(time.time()))
    signature = hmac.new(
        ADMIN_PASSWORD.encode("utf-8"),
        timestamp.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()
    return f"{timestamp}.{signature}"


def is_valid_session(token):
    try:
        timestamp_text, signature = token.split(".", 1)
        timestamp = int(timestamp_text)
    except (ValueError, AttributeError):
        return False

    if time.time() - timestamp > SESSION_MAX_AGE:
        return False

    expected = hmac.new(
        ADMIN_PASSWORD.encode("utf-8"),
        timestamp_text.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()
    return hmac.compare_digest(signature, expected)


class OmarSmadiHandler(SimpleHTTPRequestHandler):
    extensions_map = {
        **SimpleHTTPRequestHandler.extensions_map,
        ".html": "text/html; charset=utf-8",
        ".css": "text/css; charset=utf-8",
        ".js": "application/javascript; charset=utf-8",
        ".json": "application/json; charset=utf-8",
        ".db": "application/octet-stream",
    }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def send_json(self, payload, status=200):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def get_cookie(self, name):
        cookies = self.headers.get("Cookie", "")
        for cookie in cookies.split(";"):
            if "=" not in cookie:
                continue
            key, value = cookie.strip().split("=", 1)
            if key == name:
                return value
        return ""

    def is_admin_authenticated(self):
        return is_valid_session(self.get_cookie(SESSION_COOKIE))

    def redirect_to_login(self):
        self.send_response(302)
        self.send_header("Location", "/login.html")
        self.end_headers()

    def send_admin_required(self):
        self.send_json({"error": "Admin login required."}, 401)

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/admin.html" and not self.is_admin_authenticated():
            self.redirect_to_login()
            return
        if path == "/api/bookings":
            if not self.is_admin_authenticated():
                self.send_admin_required()
                return
            self.send_json({"bookings": read_bookings()})
            return
        if path == "/api/stats":
            if not self.is_admin_authenticated():
                self.send_admin_required()
                return
            self.send_json(booking_stats())
            return
        if path == "/health":
            self.send_json({
                "ok": True,
                "site": "Omar Smadi Coaching",
                "database": str(DATABASE_FILE.name),
            })
            return
        super().do_GET()

    def do_POST(self):
        path = urlparse(self.path).path
        if path == "/api/login":
            try:
                length = int(self.headers.get("Content-Length", "0"))
                payload = json.loads(self.rfile.read(length).decode("utf-8"))
            except (ValueError, json.JSONDecodeError):
                self.send_json({"error": "Invalid JSON."}, 400)
                return

            password = str(payload.get("password", ""))
            if not hmac.compare_digest(password, ADMIN_PASSWORD):
                self.send_json({"error": "Wrong password."}, 401)
                return

            token = make_session_token()
            body = json.dumps({"ok": True}).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Set-Cookie", f"{SESSION_COOKIE}={token}; HttpOnly; SameSite=Strict; Path=/; Max-Age={SESSION_MAX_AGE}")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return

        if path == "/api/logout":
            body = json.dumps({"ok": True}).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Set-Cookie", f"{SESSION_COOKIE}=; HttpOnly; SameSite=Strict; Path=/; Max-Age=0")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return

        if path != "/api/bookings":
            self.send_json({"error": "Not found"}, 404)
            return

        try:
            length = int(self.headers.get("Content-Length", "0"))
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
        except (ValueError, json.JSONDecodeError):
            self.send_json({"error": "Invalid JSON."}, 400)
            return

        booking = {
            "id": f"OS-{uuid.uuid4().hex[:8].upper()}",
            "name": clean_text(payload.get("name"), 120),
            "email": clean_text(payload.get("email"), 180),
            "phone": clean_text(payload.get("phone"), 80),
            "goal": clean_text(payload.get("goal"), 120),
            "program": clean_text(payload.get("program") or "Not sure yet", 120),
            "message": clean_text(payload.get("message"), 900),
            "createdAt": current_timestamp(),
        }

        if not booking["name"] or not booking["email"] or not booking["goal"]:
            self.send_json({"error": "Name, email, and goal are required."}, 400)
            return

        if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", booking["email"]):
            self.send_json({"error": "Please enter a valid email address."}, 400)
            return

        save_booking(booking)
        self.send_json({"ok": True, "booking": booking}, 201)


if __name__ == "__main__":
    init_database()
    migrate_legacy_json()
    server = ThreadingHTTPServer((HOST, PORT), OmarSmadiHandler)
    print(f"Omar Smadi Coaching is running at http://{HOST}:{PORT}")
    print(f"SQLite database: {DATABASE_FILE}")
    print("Press Ctrl+C to stop the server.")
    server.serve_forever()
