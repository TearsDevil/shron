"""Loopback-only real Uvicorn restart proof for SHR-DEV-092 (requires migrated disposable PostgreSQL)."""
import os
import subprocess
import sys
import time
from pathlib import Path
from urllib.parse import urlsplit
from uuid import uuid4

import httpx

ROOT=Path(__file__).resolve().parents[1]
ORIGIN="http://127.0.0.1:58492"
path="/v092/sparks"


def main():
    u=urlsplit(os.environ["DATABASE_URL"])
    if (u.scheme!="postgresql+asyncpg" or u.hostname!="127.0.0.1"
        or u.path!="/shron_mire063_ridge067" or u.query
        or os.environ.get("BOT_TOKEN")!="123456:LOCAL_TEST_BOT"
        or os.environ.get("SHRON_SPARKS092_QA")!="1" or os.environ.get("SHRON_SPARKS092_DEMO")!="1"):
        raise RuntimeError("Run on the deliberately isolated fixture.")
    with httpx.Client(base_url=ORIGIN,trust_env=False,timeout=4) as c:
        def spawn():
            p=subprocess.Popen([sys.executable,"-m","uvicorn","sparks092_app:app",
                                "--host","127.0.0.1","--port","58492"],cwd=ROOT,
                               stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            for _ in range(60):
                if p.poll() is not None:
                    raise RuntimeError("Isolated process did not start")
                try:
                    if c.get("/ready").is_success:
                        return p
                except httpx.HTTPError:
                    pass
                time.sleep(.15)
            stop(p)
            raise RuntimeError("Isolated process did not become ready")
        def stop(p):
            if p and p.poll() is None:
                p.terminate()
                try:
                    p.wait(8)
                except subprocess.TimeoutExpired:
                    p.kill()
                    p.wait(4)
        p=spawn()
        try:
            auth=c.post("/auth/telegram",json={"dev_tg_id":uuid4().int % (2**50),"dev_name":"Isolated restart 092"})
            assert auth.is_success, auth.text
            h={"Authorization":"Bearer "+auth.json()["access_token"]}
            def get():
                response=c.get(path,headers=h)
                assert response.is_success,response.text
                return response.json()
            def go(s,action):
                response=c.post(path+"/command",headers=h,json={"revision":s["revision"],"action":action})
                assert response.is_success,response.text
                return response.json()
            s=get()
            for _ in range(5): s=go(s,"demo_lethal")
            for task in ("hearth","gather","help","prepare"): s=go(s,task)
            s=go(s,"advance_12h")
            stop(p);p=spawn()
            replay=get()
            assert replay["spirit"] and replay["canRevive"] and replay["readyAt"]==s["readyAt"]
            assert replay["usedTasks"]==s["usedTasks"] and replay["revision"]==s["revision"]
            ready=replay
            restored=go(ready,"revive")
            assert restored["sparks"]==1 and restored["applied"]
            assert restored["lastOutcome"]["kind"]=="revived"
            stop(p);p=spawn()
            replay=go(ready,"revive")
            assert not replay["applied"] and replay["sparks"]==1 and replay["revision"]==restored["revision"]
            assert replay["lastOutcome"]==restored["lastOutcome"]
            print("PASS: real Uvicorn restarts preserved spirit preparation, one free return and replay receipt.")
        finally:
            stop(p)


if __name__=="__main__":
    main()
