"""Loopback-only 0.7.7 drain -> exact 0.7.6 -> candidate receipt rehearsal."""
import asyncio
import hashlib
import hmac
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from urllib.parse import urlencode, urlsplit

import asyncpg
import httpx

ROOT = Path(__file__).resolve().parents[1]
ROLLBACK = "4ae7a4aa0d272aa55b96b2fc31b5cbc258e4e7bd"
TEST_BOT = "123456:LOCAL_TEST_BOT"
ADDR = "127.0.0.1"
PORT = 58091
HUNT = "/v087/hunt"
URL = os.environ["DATABASE_URL"]
assert os.environ.get("BOT_TOKEN") == TEST_BOT
assert os.environ.get("APP_ENV") in {"development", "test"}
bits = urlsplit(URL)
assert bits.scheme == "postgresql+asyncpg" and bits.hostname == ADDR and bits.path == "/shron_mire063_ridge067" and not bits.query
assert bits.port not in {None, 5432}, "Explicit per-test disposable port required"
OLD = Path(sys.argv[1]).resolve()
assert subprocess.check_output(["git", "-C", str(OLD), "rev-parse", "HEAD"], text=True).strip() == ROLLBACK
assert not subprocess.check_output(["git", "-C", str(OLD), "status", "--porcelain"], text=True).strip()
GATE = ROOT / "qa/shron090a_hunt_rollback_gate.sql"


async def occupancy():
    con = await asyncpg.connect(URL.replace("postgresql+asyncpg://", "postgresql://", 1))
    try:
        # Run the same script, retaining its read-only transaction and timeout.
        commands = "\n".join(line.partition("--")[0] for line in GATE.read_text().splitlines()).split(";")
        result = None
        for cmd in (part.strip() for part in commands if part.strip()):
            if cmd.startswith("WITH"):
                result = dict(await con.fetchrow(cmd))
            else:
                await con.execute(cmd)
        assert result is not None
        return result
    finally:
        await con.close()


async def wait(client, version, accepting):
    for _ in range(80):
        try:
            health = await client.get("/health")
            ready = await client.get("/ready")
            body = health.json()
            if health.is_success and ready.is_success and body.get("version") == version and ready.json()["database_revision"] == "0004_bestiary084":
                if accepting is None:
                    assert body["commit"] == ROLLBACK
                else:
                    assert body["hunt087_accept_new"] == accepting
                return
        except (httpx.HTTPError, ValueError):
            pass
        await asyncio.sleep(.2)
    raise RuntimeError(f"Local {version} did not become ready")


def launch(old=False, accepting=True):
    checkout = OLD if old else ROOT
    env = {**os.environ,
           "PYTHONPATH": f"{checkout / 'backend'}:{ROOT / 'qa'}",
           "GAME_DATA_DIR": str(checkout / "game_data"),
           "HUNT087_ACCEPT_NEW": str(accepting).lower(),
           "RENDER_GIT_COMMIT": ROLLBACK if old else "shron090a-local-rehearsal",
           "SHRON_FRONTEND_DIR": str(checkout / "frontend/dist")}
    return subprocess.Popen([sys.executable, "-m", "uvicorn",
                             ("app.main:app" if old else "hunt088_app:app"),
                             "--host", ADDR, "--port", str(PORT)],
                            cwd=checkout, env=env, stdout=subprocess.DEVNULL)


def stop(proc):
    if proc.poll() is not None:
        return
    proc.terminate()
    try:
        proc.wait(timeout=8)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait(timeout=4)


def initdata():
    parts = {"auth_date": str(int(time.time())),
             "user": json.dumps({"id": 1700870390, "first_name":"Тест"}, ensure_ascii=False)}
    key = hmac.new(b"WebAppData", TEST_BOT.encode(), hashlib.sha256).digest()
    canonical = "\n".join(f"{k}={v}" for k,v in sorted(parts.items()))
    parts["hash"] = hmac.new(key, canonical.encode(), hashlib.sha256).hexdigest()
    return urlencode(parts)


async def authenticate(client):
    response = await client.post("/auth/telegram", json={"init_data":initdata()})
    assert response.status_code == 200, response.text
    value = response.json()
    return value["snapshot"]["me"]["id"], {"Authorization":"Bearer "+value["access_token"]}


async def request(client, headers, path):
    r = await client.get(path, headers=headers)
    assert r.status_code == 200, r.text
    return r.json()


async def command(client, headers, state, action, **data):
    r = await client.post(HUNT+"/command", headers=headers,
                          json={"revision":state["revision"],"action":action,**data})
    assert r.status_code == 200, r.text
    return r.json()


async def main():
    empty = await occupancy()
    assert empty == dict(tracks=0,active=0,unknown=0,idle=0,terminal=0,hunt_clear_for_rollback=True)
    async with httpx.AsyncClient(base_url=f"http://{ADDR}:{PORT}", timeout=5, trust_env=False) as client:
        proc = launch()
        try:
            await wait(client, "0.7.7", True)
            who, headers = await authenticate(client)
            subprocess.run([sys.executable,"qa/hunt087_seed.py",who,"390"], cwd=ROOT, check=True)
            idle = await request(client, headers, HUNT)
            state = await command(client, headers, idle, "start", enemyId="slope_wolf")
            assert state["status"]=="tracks" and state["remaining"]==9
            track_gate = await occupancy()
            assert track_gate["tracks"]==1 and not track_gate["hunt_clear_for_rollback"]
            state = await command(client, headers, state, "ambush")
            assert state["status"]=="active"
            active_gate = await occupancy()
            assert active_gate["active"]==1 and not active_gate["hunt_clear_for_rollback"]
            stop(proc)
            proc = launch(accepting=False)
            await wait(client, "0.7.7", False)
            resumed = await request(client, headers, HUNT)
            assert resumed["combat"]=={**state["combat"], "commandApplied":False}
            assert resumed["revision"]==state["revision"]
            for _ in range(16):
                if resumed["status"]!="active":
                    break
                battle = resumed["combat"]
                intent = battle["enemy"]["intent"]["id"]
                allowed = {row["id"] for row in battle["actions"] if row["enabled"]}
                options = ("heavy","attack","guard") if battle["opening"] or intent=="rest" else (
                    ("dodge","guard") if intent=="pounce" else ("flank","guard"))
                resumed = await command(client, headers, resumed, next(x for x in options if x in allowed))
            assert resumed["status"]=="victory"
            closed = await occupancy()
            assert closed["terminal"]==1 and closed["hunt_clear_for_rollback"]
            bag = (await request(client, headers, "/hut/snapshot"))["me"]["inventory"]
            assert sum(x["quantity"] for x in bag if x["template_code"]=="hunt_trophy_wolf_pelt")==1
            stop(proc)
            proc = launch(old=True, accepting=False)
            await wait(client, "0.7.6", None)
            old_who, old_headers = await authenticate(client)
            after = (await request(client, old_headers, "/hut/snapshot"))["me"]["inventory"]
            assert old_who==who and {x["id"]:x for x in after}=={x["id"]:x for x in bag}
            assert (await client.get(HUNT,headers=old_headers)).status_code==404
            stop(proc)
            proc = launch(accepting=False)
            await wait(client, "0.7.7", False)
            restored = await request(client, headers, HUNT)
            assert restored["revision"]==resumed["revision"] and restored["receipt"]==resumed["receipt"]
            assert restored["trophyProgress"]["owned"]==1
            print("PASS: tracks/active block, actual restart and victory in drain, 0.7.6 ready on same schema, inventory and receipt retained")
        finally:
            stop(proc)


if __name__ == "__main__":
    asyncio.run(main())
