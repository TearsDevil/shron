"""Disposable rehearsal helper. Only test credentials, numeric loopback, and the known QA DB."""
import asyncio
import hashlib
import hmac
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from urllib.error import HTTPError
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen

import asyncpg

PORT = 58085
actor = 1700850001
db = os.environ["DATABASE_URL"]
d = urlsplit(db)
bot = "123456:LOCAL_TEST_BOT"
assert d.scheme == "postgresql+asyncpg" and d.hostname == "127.0.0.1"
assert d.path == "/shron_mire063_ridge067" and not d.query and not d.fragment
assert os.environ["APP_ENV"] == "development" and os.environ["BOT_TOKEN"] == bot
token_path = Path(os.environ["RUNNER_TEMP"]) / "shron085-actor.json"
state_path = Path(os.environ["RUNNER_TEMP"]) / "shron085-observation.json"


def request(path, data=None, token=None):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = "Bearer " + token
    req = Request(f"http://127.0.0.1:{PORT}{path}", data=None if data is None else json.dumps(data).encode(), headers=headers)
    try:
        with urlopen(req, timeout=8) as r:
            return r.status, json.load(r)
    except HTTPError as e:
        return e.code, json.loads(e.read())


def ok(path, data=None, token=None):
    status, payload = request(path, data, token)
    assert status == 200, (path, status, payload.get("detail"))
    return payload


def login():
    parts = dict(auth_date=str(int(time.time())), user=json.dumps(dict(id=actor, first_name="Rollback QA")))
    key = hmac.new(b"WebAppData", bot.encode(), hashlib.sha256).digest()
    parts["hash"] = hmac.new(key, "\n".join(f"{k}={v}" for k, v in sorted(parts.items())).encode(), hashlib.sha256).hexdigest()
    a = ok("/auth/telegram", {"init_data": urlencode(parts)})
    return a["access_token"], a["snapshot"]["me"]["id"]


async def saved(who):
    connection = await asyncpg.connect(db.replace("postgresql+asyncpg:", "postgresql:", 1))
    try:
        row = await connection.fetchrow("""
          SELECT to_jsonb(c)-'bestiary084' AS hero, c.bestiary084 AS observation,
                 (SELECT coalesce(jsonb_agg(to_jsonb(i) ORDER BY i.id), '[]'::jsonb) FROM items i WHERE i.owner_char_id=c.id) AS bag
          FROM characters c WHERE c.id=$1::uuid
        """, who)
        return {k: json.loads(v) for k, v in dict(row).items()}
    finally:
        await connection.close()


phase = sys.argv[1]
if phase == "create":
    token, who = login()
    token_path.write_text(json.dumps(dict(token=token, who=who)))
elif phase == "observe":
    token, who = tuple(json.loads(token_path.read_text()).values())
    subprocess.run([sys.executable, "qa/ridge067_seed.py", who, "restore"], check=True, stdout=subprocess.DEVNULL)
    before = ok("/v084/bestiary", token=token)
    assert all(not e["known"] for e in before["entries"])
    st = ok("/v067/ridge", token=token)
    for act in ["talk", "read_signal_track", "depart", "ridge_high", "face"]:
        if act == "face" and st["step"] == "ascent":
            st = ok("/v067/ridge/command", {"action": "ridge_high", "revision": st["revision"]}, token)
        st = ok("/v067/ridge/command", {"action": act, "revision": st["revision"]}, token)
    assert st["step"] == "battle"
    known = [row for row in ok("/v084/bestiary", token=token)["entries"] if row["known"]]
    assert len(known) == 1 and known[0]["encounters"] == 1 and known[0]["wins"] == 0
    state_path.write_text(json.dumps(dict(saved=asyncio.run(saved(who)), known=known, ridge=st)))
    print("OBSERVATION exactly one encounter created by real Ridge commands")
elif phase in ["old", "new"]:
    token, who = tuple(json.loads(token_path.read_text()).values())
    original = json.loads(state_path.read_text())
    assert asyncio.run(saved(who)) == original["saved"], "Persistent hero, bestiary or inventory changed"
    live = ok("/v067/ridge", token=token)
    for key in ["step", "revision", "battle"]:
        assert live[key] == original["ridge"][key], key
    if phase == "new":
        assert [row for row in ok("/v084/bestiary", token=token)["entries"] if row["known"]] == original["known"]
    else:
        assert request("/v084/bestiary", token=token)[0] == 404
    assert asyncio.run(saved(who)) == original["saved"], "Server read mutated the save"
    print(f"{phase.upper()} exact hero, bag, battle and bestiary retained")
