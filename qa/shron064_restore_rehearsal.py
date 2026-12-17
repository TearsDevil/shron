"""Disposable database, sequential candidate → exact 0.6.0 → candidate processes."""
import asyncio
from contextlib import asynccontextmanager
import os
from pathlib import Path
import subprocess
import sys
from urllib.parse import urlparse

import httpx
from sqlalchemy import text
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.domains.world import mire063 as story
from app.models.game import Character
from tests.test_mire060 import community, command, game_view, items_by_code, make_hero, ok

NEW = Path(__file__).resolve().parents[1]
OLD = Path(sys.argv[1]).resolve()
BASE = "http://127.0.0.1:58646"
BASE_SHA = "b6092114bfcca4abb96f7e243872b3151e335a22"


@asynccontextmanager
async def running(root):
    env = {**os.environ, "PYTHONPATH": str(root / "backend"), "GAME_DATA_DIR": str(root / "game_data"),
           "MIRE063_MODE": "drain", "APP_ENV": "development"}
    proc = subprocess.Popen([sys.executable,"-m","uvicorn","app.main:app","--host","127.0.0.1","--port","58646",
                             "--log-level","warning"], cwd=root, env=env)
    try:
        async with httpx.AsyncClient(base_url=BASE,timeout=10,trust_env=False) as client:
            for _ in range(100):
                try:
                    if (await client.get("/ready")).is_success:
                        break
                except httpx.TransportError:
                    pass
                if proc.poll() is not None:
                    raise RuntimeError(f"API ended: {proc.returncode}")
                await asyncio.sleep(.2)
            else:
                raise RuntimeError("API did not get ready")
            yield client
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()


async def main():
    url=urlparse(os.environ["DATABASE_URL"])
    if not (url.hostname=="127.0.0.1" and url.port==55646 and url.path=="/shron_mire063_ops"
            and not url.query and not url.fragment and os.environ.get("BOT_TOKEN")=="123456:LOCAL_TEST_BOT"
            and subprocess.check_output(["git","rev-parse","HEAD"],cwd=OLD,text=True).strip()==BASE_SHA):
        raise SystemExit("Require the disposable rehearsal database, dummy bot and exact 0.6.0 checkout")
    engine=create_async_engine(os.environ["DATABASE_URL"])
    sessions=async_sessionmaker(engine,expire_on_commit=False)
    sql=(NEW/"qa/shron064_rollback_gate.sql").read_text().split("READ ONLY;",1)[1].rsplit("COMMIT;",1)[0].strip()
    async def gate():
        async with sessions() as db:
            await db.execute(text("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY"))
            return (await db.execute(text(sql))).mappings().one()
    async def story_command(c,h,v,action):
        r=await c.post("/v063/mire/command",headers=h,json={"revision":v["revision"],"action":action})
        assert r.status_code==200,(action,r.text)
        return r.json()
    try:
        async with running(NEW) as c:
            old,h_old=await make_hero(c,sessions,arm=True)
            v=await game_view(c,h_old)
            for action in ("mire:brief:cautious","depart:mire","mire:approach","mire:force"):
                v=await ok(c,h_old,v,action)
            assert v["edge"]["mire"]=="return"
            won,h_won=await make_hero(c,sessions)
            async with sessions() as db:
                player=await db.get(Character,won)
                report=story.initial()
                report.update(status="report",episode="sluice",decision="restore",rewardStatus="earned")
                player.narrative={**player.narrative,story.KEY:report}
                await db.commit()
            assert not (await gate())["permits_060_if_old_handler_unchanged"]
            completed=await story_command(c,h_won,report,"report")
            assert completed["rewardStatus"]=="granted" and completed["status"]=="complete"
            assert (await gate())["permits_060_if_old_handler_unchanged"]
            assert not (await gate())["permits_0521"]
            bag_before=await items_by_code(sessions,old)
            stock_before=await community(sessions,old)

        async with running(OLD) as c:
            resumed=await game_view(c,h_old)
            assert resumed["edge"]["mire"]=="return"
            finished=await ok(c,h_old,resumed,"mire:return")
            replay=await command(c,h_old,resumed["revision"],"mire:return")
            assert replay.status_code==200
            assert replay.json()["returnSummary"]==finished["returnSummary"]
            receipt=finished["returnSummary"]
            assert receipt["mireOutcome"]=="A_FULL"
            assert (await items_by_code(sessions,old))["bog_oak"]==bag_before["bog_oak"]+2
            assert (await community(sessions,old))[0]["marsh_slime"]==stock_before[0]["marsh_slime"]+1
            await ok(c,h_old,finished,"mire:debrief")
            await ok(c,h_won,await game_view(c,h_won),"rest")
            assert (await items_by_code(sessions,won))[story.TROPHY["code"]]==1
            assert (await gate())["permits_0521"]  # predicate only; .5.21 not launched
        async with running(NEW) as c:
            # Off/drain hides completed story by design; rely on locked server data,
            # read within this disposable DB only.
            async with sessions() as db:
                saved=(await db.get(Character,won)).narrative[story.KEY]
                assert saved["status"]=="complete" and saved["decision"]=="restore"
            assert (await items_by_code(sessions,won))[story.TROPHY["code"]]==1
            assert (await game_view(c,h_old))["returnSummary"]==receipt
        print("PASS candidate → exact 0.6.0 → candidate; one old receipt, one community award, one new trophy")
    finally:
        await engine.dispose()


if __name__=="__main__":
    asyncio.run(main())
