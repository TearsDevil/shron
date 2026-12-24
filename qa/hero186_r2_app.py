"""Disposable test fixture; unchanged native game rules."""
from pathlib import Path
import os
from ux179_app import app
from app.domains.combat import coop_battle157
if path := os.getenv("SHRON_COOP157_CLOCK"):
    normal = coop_battle157.clock
    f = Path(path)
    coop_battle157.clock = lambda: normal() + (int(f.read_text()) if f.exists() else 0)
