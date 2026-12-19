"""Disposable route rehearsal ONLY; never import in backend or deploy workflows."""
import contextvars
import os
from pathlib import Path
import re
import time
from urllib.parse import urlsplit

db = urlsplit(os.environ["DATABASE_URL"])
assert os.environ.get("APP_ENV") == "development"
assert os.environ.get("BOT_TOKEN") == "123456:LOCAL_TEST_BOT"
assert os.environ.get("SHRON_QA_ACCELERATED_077") == "1"
assert (db.scheme, db.hostname, db.path, db.query, db.fragment) == (
    "postgresql+asyncpg", "127.0.0.1", "/shron_mire063_ridge067", "", "")
clock_file = Path(os.environ["SHRON_QA_CLOCK_FILE"]).resolve(strict=True)
assert clock_file.parent == Path("/tmp") and re.fullmatch(r"shron-qa077-clock-[A-Za-z0-9]+", clock_file.name)
assert clock_file.stat().st_uid == os.getuid() and clock_file.stat().st_mode & 0o077 == 0
assert clock_file.read_text().strip() == "0"

from app.main import app as backend  # noqa: E402

real_time = time.time
auth_request = contextvars.ContextVar("shron_qa_auth_request", default=False)

def virtual_time():
    if auth_request.get():
        return real_time()
    offset = int(clock_file.read_text())
    if not 0 <= offset <= 20000:
        raise ValueError("Disallowed rehearsal clock offset")
    return real_time() + offset

time.time = virtual_time

async def app(scope, receive, send):
    is_http = scope["type"] == "http"
    if is_http and scope.get("client", ("",))[0] != "127.0.0.1":
        await send({"type":"http.response.start","status":403,"headers":[]})
        await send({"type":"http.response.body","body":b""})
        return
    marker = auth_request.set(is_http and scope.get("path","").startswith("/auth/"))
    async def with_marker(message):
        if message["type"] == "http.response.start":
            message["headers"] = [*message.get("headers", []), (b"x-shron-clock", b"isolated-qa077")]
        await send(message)
    try:
        await backend(scope, receive, with_marker)
    finally:
        auth_request.reset(marker)
