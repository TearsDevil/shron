"""QA-only ASGI wrapper: monkeypatch elapsed idle time, never read/write the DB."""
import ipaddress
import os
from pathlib import Path
import re
import time
from types import SimpleNamespace
from urllib.parse import urlparse
from unittest.mock import patch

db = urlparse(os.environ["DATABASE_URL"])
assert os.environ.get("APP_ENV")=="development" and os.environ.get("MIRE063_MODE")=="on"
assert ipaddress.ip_address(db.hostname).is_loopback and not db.query
assert re.fullmatch(r"/shron_mire063_natural(?:_[a-z0-9_]+)?", db.path)
offset = Path(os.environ["SHRON_IDLE_CLOCK"])
assert offset.is_absolute() and offset.is_file()
from app.main import app
from app.domains.world import survival, mire060
from app.api import mire_063

def now():
    return time.time()+int(offset.read_text())

# Only the already existing elapsed-rest/recovery clock is advanced. TLS,
# authorization, cooldown outside these world modules and timers stay real.
for module in (survival, mire_063, mire060):
    patch.object(module, "time", SimpleNamespace(time=now)).start()

# Departures use the calendar's day/night phase. Advance that same calendar
# only when the scenario elects to wait for an actual new phase at home.
from datetime import datetime, timezone
from app.domains.hut import service as hut_service

cycle = hut_service.compute_msk_cycle
patch.object(hut_service, "compute_msk_cycle",
             lambda instant=None: cycle(instant or datetime.fromtimestamp(now(), timezone.utc))).start()
