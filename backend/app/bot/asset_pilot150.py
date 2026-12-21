"""Private, expiring Telegram invitation for the asset-delivery experiment."""
import hashlib
import hmac
import re
import time

# Digest of a random 192-bit invitation; the invitation itself is delivered privately.
INVITE_SHA256 = "8df20380ddfede06e2d9effcd78bac4d93e38500ad37e34f7ae41a26a36321fe"
INVITE_UNTIL = 1798675200  # 2026-12-31 00:00 UTC
TTL = 48 * 60 * 60


def invite_matches(value: str, now: int) -> bool:
    return (
        now < INVITE_UNTIL
        and re.fullmatch(r"[A-Za-z0-9_-]{32}", value) is not None
        and hmac.compare_digest(hashlib.sha256(value.encode()).hexdigest(), INVITE_SHA256)
    )


def _tag(key: str, user_id: int, expiry: int) -> str:
    return hmac.new(key.encode(), f"shron:asset-pilot150:{user_id}:{expiry}".encode(), hashlib.sha256).hexdigest()


def issue_claim(key: str, user_id: int, now: int | None = None) -> str:
    expiry = min((int(time.time()) if now is None else now) + TTL, INVITE_UNTIL)
    return f"{expiry}.{_tag(key, user_id, expiry)}"


def valid_claim(key: str, user_id: int, claim: str, now: int | None = None) -> bool:
    if not key or not re.fullmatch(r"[0-9]{10}\.[0-9a-f]{64}", claim):
        return False
    expiry_text, tag = claim.split(".")
    expiry = int(expiry_text)
    current = int(time.time()) if now is None else now
    return current < expiry <= min(current + TTL, INVITE_UNTIL) and hmac.compare_digest(tag, _tag(key, user_id, expiry))
