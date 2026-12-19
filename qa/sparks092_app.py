"""An opt-in disposable stand; the production app never imports this module."""
from secrets import compare_digest
import os
import time
from uuid import UUID

if any(os.environ.get(key) for key in ("RENDER","RENDER_SERVICE_ID","RENDER_GIT_COMMIT")):
    raise RuntimeError("The Five Sparks prototype is not deployable to Render.")
if os.environ.get("SHRON_SPARKS092_QA") != "1":
    raise RuntimeError("The Five Sparks prototype requires explicit local opt-in.")

from fastapi import APIRouter, HTTPException, Request, Response
from fastapi.responses import FileResponse
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.hut import Database, UserId, load_character
from app.core.config import settings
from app.core.database import engine
from app.domains.world import ridge067
from app.main import app, static_dist
import sparks092_rules as rules

KEY = "_sparks092_qa"

def is_private(url):
    return (settings.app_env.strip().lower() in {"test","development"}
            and compare_digest(settings.bot_token,"123456:LOCAL_TEST_BOT")
            and ridge067.isolated(url)
            and not url.query and url.host in {"127.0.0.1","::1"}
            and not any(os.environ.get(key) for key in ("RENDER","RENDER_SERVICE_ID","RENDER_GIT_COMMIT"))
            and os.environ.get("SHRON_SPARKS092_QA") == "1")

if not is_private(engine.url):
    raise RuntimeError("Use the disposable loopback Ridge PostgreSQL database and test bot.")

router=APIRouter(prefix="/v092/sparks",tags=["Isolated prototype"])


class Command(BaseModel):
    model_config=ConfigDict(extra="forbid")
    revision:int=Field(strict=True,ge=0)
    action:str=Field(max_length=32,pattern=r"^[a-z0-9_]+$")


def local_client(request):
    return request.client is not None and request.client.host in {"127.0.0.1","::1"}


def scope(db, response, request):
    if not local_client(request) or not is_private(db.get_bind().url):
        raise HTTPException(404,"Прототип недоступен")
    response.headers["Cache-Control"]="private, no-store"
    return os.environ.get("SHRON_SPARKS092_DEMO") == "1"


def saved(raw, wall):
    state=raw.get(KEY)
    if state is None:
        return rules.initial(wall)
    if state.get("v") != 2:
        raise HTTPException(409,"Эта версия состояния стенда не поддерживается.")
    return state


@router.get("")
async def state(response:Response,request:Request,user_id:UUID=UserId,db:AsyncSession=Database):
    demo=scope(db,response,request)
    char=await load_character(db,user_id)
    wall=int(time.time())
    current=saved(char.narrative or {},wall)
    return rules.view(current,wall+current["clockOffset"],demo=demo)


@router.post("/command")
async def command(body:Command,response:Response,request:Request,user_id:UUID=UserId,db:AsyncSession=Database):
    demo=scope(db,response,request)
    char=await load_character(db,user_id,lock=True)
    wall=int(time.time())
    raw=dict(char.narrative or {})
    current=saved(raw,wall)
    now=wall+current["clockOffset"]
    if body.revision < current["revision"]:
        return rules.view(current,now,demo=demo)
    if body.revision != current["revision"]:
        raise HTTPException(409,"Сначала обновите состояние искр.")
    try:
        updated=rules.apply(current,body.action,now,demo=demo)
    except rules.Rejected as e:
        raise HTTPException(409,str(e)) from e
    char.narrative={**raw,KEY:updated}
    await db.commit()
    return rules.view(updated,wall+updated["clockOffset"],demo=demo,applied=True)


app.include_router(router)

@app.get("/experiments/five-sparks", include_in_schema=False)
async def prototype_index(request:Request):
    if not local_client(request) or not is_private(engine.url) or static_dist is None:
        raise HTTPException(404,"Прототип недоступен")
    return FileResponse(static_dist/"index.html", headers={"Cache-Control":"no-store"})
