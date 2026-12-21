"""Optional Telegram playtest link. It is absent unless the owner enables it."""
import re


def feedback_invite(raw: str) -> str:
    value = raw.strip()
    if re.fullmatch(r"https://t\.me/\+[A-Za-z0-9_-]{8,64}", value):
        return value
    return ""
