"""Email sign-in and public God identities."""

from dataclasses import dataclass
from email.message import EmailMessage
from hashlib import sha256
from hmac import digest
from os import environ
import re
from pathlib import Path
from secrets import randbelow, token_urlsafe
from smtplib import SMTP
from ssl import create_default_context
from tempfile import NamedTemporaryFile
from time import time
from unicodedata import category, name as unicode_name, normalize

COOKIE = "hero_account"
SESSION_SECONDS = 30 * 86400
CODE_SECONDS = 600
SEND_INTERVAL = 60
MAX_DAILY_SENDS = 8
MAX_ATTEMPTS = 5
EMAIL_PATTERN = re.compile(r"[^\s<>@]+@[^\s<>@]+\.[^\s<>@]+")
CODE_PATTERN = re.compile(r"[0-9]{6}")
STAGE_TEST_EMAIL = "test@test.ru"
STAGE_TEST_CODE = "0000"
CONFUSABLES = str.maketrans("асеорхуікмтнв", "aceopxyikmthb")

SCHEMA = (
    """CREATE TABLE IF NOT EXISTS god_accounts (
        id TEXT PRIMARY KEY, email TEXT NOT NULL UNIQUE, created_at DOUBLE PRECISION NOT NULL,
        owner_token TEXT NOT NULL UNIQUE)""",
    """CREATE TABLE IF NOT EXISTS god_names (
        account_id TEXT PRIMARY KEY REFERENCES god_accounts(id),
        name_key TEXT NOT NULL UNIQUE, name TEXT NOT NULL)""",
    """CREATE TABLE IF NOT EXISTS god_otp (
        email TEXT PRIMARY KEY, code_hash TEXT NOT NULL, sent_at DOUBLE PRECISION NOT NULL,
        window_start DOUBLE PRECISION NOT NULL, sends INTEGER NOT NULL,
        attempts INTEGER NOT NULL, consumed INTEGER NOT NULL)""",
    """CREATE TABLE IF NOT EXISTS god_sessions (
        token_hash TEXT PRIMARY KEY, account_id TEXT NOT NULL REFERENCES god_accounts(id),
        expires_at DOUBLE PRECISION NOT NULL)""",
    "CREATE INDEX IF NOT EXISTS god_sessions_expiry ON god_sessions(expires_at)",
)
ACCOUNT_QUERY = """SELECT account.id, account.created_at, names.name, account.owner_token
    FROM god_accounts account LEFT JOIN god_names names ON names.account_id = account.id"""


@dataclass(frozen=True)
class Account:
    id: str
    created_at: float
    god_name: str | None
    owner_token: str


def smtp_sender(host, port, sender, *, username=None, password=None):
    def send(email, code):
        message = EmailMessage()
        message["From"], message["To"] = sender, email
        message["Subject"] = "The Wayward sign-in code"
        message.set_content(f"Your one-time sign-in code is {code}. It expires in 10 minutes.")
        with SMTP(host, port, timeout=8) as smtp:
            smtp.starttls(context=create_default_context())
            if username:
                smtp.login(username, password)
            smtp.send_message(message)

    return send


def development_outbox(directory):
    path = Path(directory)
    path.mkdir(parents=True, exist_ok=True)

    def send(email, code):
        with NamedTemporaryFile(mode="w", encoding="utf-8", dir=path, suffix=".txt", delete=False) as message:
            message.write(f"To: {email}\nThe Wayward sign-in code: {code}\n")

    return send


def normalize_email(value):
    email = value.strip().casefold()
    if len(email) > 254 or EMAIL_PATTERN.fullmatch(email) is None or not email.isascii():
        raise ValueError("Enter a valid email address")
    return email


def normalize_god_name(value):
    if any(category(char).startswith("C") for char in value):
        raise ValueError("The God name contains a control character")
    name = " ".join(normalize("NFC", value).split())
    if not 2 <= len(name) <= 24 or not any(char.isalpha() for char in name):
        raise ValueError("Enter a God name with 2 to 24 characters")
    if any(not (category(char)[0] in "LMN" or char in " -'’") for char in name):
        raise ValueError("Use letters, numbers, spaces, apostrophes, or hyphens in the God name")
    scripts = {unicode_name(char, "").split(" ", 1)[0] for char in name if char.isalpha()}
    if len(scripts) != 1 or not scripts <= {"LATIN", "CYRILLIC"}:
        raise ValueError("Use one alphabet for the God name")
    key = normalize("NFKC", name).casefold().replace("’", "'")
    return name, key.translate(CONFUSABLES)


class Accounts:
    def __init__(self, db_factory, secret, send_code, *, now=time, stage_test_otp=False):
        if len(secret) < 32:
            raise ValueError("The account secret must contain at least 32 bytes")
        self.db_factory = db_factory
        self.secret = secret
        self.send_code = send_code
        self.now = now
        self.stage_test_emails = set()
        if stage_test_otp:
            self.stage_test_emails.add(STAGE_TEST_EMAIL)
            extra_emails = environ.get("HERO_REMOTE_STAGE_TEST_EMAILS", "")
            self.stage_test_emails.update(normalize_email(email) for email in extra_emails.split(",") if email.strip())
        with self.db_factory() as db:
            for statement in SCHEMA:
                db.execute(statement)
            for email in sorted(self.stage_test_emails):
                self._ensure_account(db, email, now())

    @staticmethod
    def _ensure_account(db, email, now):
        db.execute("INSERT INTO god_accounts VALUES (?, ?, ?, ?) ON CONFLICT (email) DO NOTHING",
                   (token_urlsafe(18), email, now, token_urlsafe(32)))

    def _code_hash(self, email, code):
        return digest(self.secret, f"otp:{email}:{code}".encode(), "sha256").hex()

    def request_code(self, email):
        email = normalize_email(email)
        now = self.now()
        stage_test = email in self.stage_test_emails
        code = STAGE_TEST_CODE if stage_test else f"{randbelow(1_000_000):06d}"
        with self.db_factory() as db:
            allowed = db.execute("""
                INSERT INTO god_otp VALUES (?, ?, ?, ?, 1, 0, 0)
                ON CONFLICT (email) DO UPDATE SET
                    code_hash = excluded.code_hash, sent_at = excluded.sent_at,
                    window_start = CASE WHEN god_otp.window_start <= ? THEN excluded.window_start
                                        ELSE god_otp.window_start END,
                    sends = CASE WHEN god_otp.window_start <= ? THEN 1 ELSE god_otp.sends + 1 END,
                    attempts = 0, consumed = 0
                WHERE god_otp.sent_at <= ? AND (god_otp.window_start <= ? OR god_otp.sends < ?)
                RETURNING email
                """, (email, self._code_hash(email, code), now, now, now - 86400, now - 86400,
                      now - SEND_INTERVAL, now - 86400, MAX_DAILY_SENDS)).fetchone()
        if allowed and not stage_test:
            self.send_code(email, code)

    def verify(self, email, code):
        email = normalize_email(email)
        stage_code = email in self.stage_test_emails and code == STAGE_TEST_CODE
        if CODE_PATTERN.fullmatch(code) is None and not stage_code:
            return None
        now = self.now()
        with self.db_factory() as db:
            attempt = db.execute("""
                UPDATE god_otp SET attempts = attempts + 1,
                    consumed = CASE WHEN code_hash = ? THEN 1 ELSE 0 END
                WHERE email = ? AND sent_at > ? AND attempts < ? AND consumed = 0
                RETURNING consumed
                """, (self._code_hash(email, code), email, now - CODE_SECONDS, MAX_ATTEMPTS)).fetchone()
            if attempt is None or not attempt[0]:
                return None
            self._ensure_account(db, email, now)
            account = Account(*db.execute(ACCOUNT_QUERY + " WHERE account.email = ?", (email,)).fetchone())
            token = token_urlsafe(32)
            db.execute("DELETE FROM god_sessions WHERE expires_at <= ?", (now,))
            db.execute("INSERT INTO god_sessions VALUES (?, ?, ?)",
                       (sha256(token.encode()).hexdigest(), account.id, now + SESSION_SECONDS))
        return account, token

    def lookup(self, token):
        if not token or len(token) != 43 or not token.isascii():
            return None
        with self.db_factory() as db:
            row = db.execute(ACCOUNT_QUERY + """
                JOIN god_sessions session ON session.account_id = account.id
                WHERE session.token_hash = ? AND session.expires_at > ?
                """, (sha256(token.encode()).hexdigest(), self.now())).fetchone()
        return Account(*row) if row else None

    def logout(self, token):
        if token and len(token) == 43 and token.isascii():
            with self.db_factory() as db:
                db.execute("DELETE FROM god_sessions WHERE token_hash = ?", (sha256(token.encode()).hexdigest(),))

    def name_god(self, account, value):
        name, key = normalize_god_name(value)
        with self.db_factory() as db:
            db.execute("INSERT INTO god_names VALUES (?, ?, ?) ON CONFLICT DO NOTHING", (account.id, key, name))
            row = db.execute(ACCOUNT_QUERY + " WHERE account.id = ? AND names.name_key = ?",
                             (account.id, key)).fetchone()
        return Account(*row) if row else None
