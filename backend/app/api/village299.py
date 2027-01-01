"""Private, version-pinned personal story. Persist only server-validated actions."""
from functools import lru_cache
import json
import uuid

from fastapi import APIRouter, HTTPException, Response
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.hut import Database, UserId, load_character
from app.core.config import settings
from app.domains.world import village300, village301, village312, village313, village314, village315, village316, village331, village588, fate201, custody201, life153
from app.domains.hut.service import publish_resident
from sqlalchemy import select
from app.models.game import Character,Hut

router = APIRouter(prefix="/v030/village299")
KEY = "village299"


class Turn(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    revision: int = Field(ge=0, le=512)
    action: str = Field(min_length=1, max_length=48)
    enter_adventure: bool = False
    enter_economy: bool = False
    item_uuid: str | None = Field(default=None,max_length=36)


@lru_cache(maxsize=1)
def book():
    return json.loads((settings.game_data_dir / "village299_v1.json").read_text(encoding="utf8"))


def scene_for(node, limit=36):
    if 1<=node<=36:return book()["nodes"].get(str(node))
    if 37<=node<=limit:return village312.edition()["nodes"].get(str(node))
    return None

def options(node, facts, version=1, limit=36):
    opts=(scene_for(node,limit) or {}).get("opts", [])
    if version==2:opts=village301.extend(node,opts)
    return [o for o in opts
            if set(o["need"]) <= facts and
            (o["to"] != node or not set(o["add"]) <= facts)]


def replay(path,version=1,limit=36):
    node, facts, journal = 1, set(), []
    for action in path:
        pick = (village331.exit_option(node) if 73<=node<=84 and limit>=84 and action==village331.exit_id(node) else
                next((o for o in options(node, facts,version,limit) if o["id"] == action), None))
        if not pick:
            raise HTTPException(409, "Запись не совпадает с главой. Путь сохранён.")
        facts.update(pick["add"])
        notes=book()["notes"] if node<=36 else {**book()["notes"],**village312.edition()["notes"]}
        result = " ".join(notes.get(f, "") for f in pick["add"]).strip()
        journal.append(dict(scene=node, label=pick["label"], result=result))
        node = pick["to"]
    return node, facts, journal


def view(path,version=1,limit=36,*,replay_limit=None):
    node, facts, journal = replay(path,version,replay_limit if replay_limit is not None else limit)
    scene = scene_for(node,limit)
    title = scene["title"] if scene else "Продолжение следует"
    text = scene["text"] if scene else "Путь записан. Следующая сцена пока закрыта."
    if node == 7 and "story" in facts:
        text = "Лука пододвигает полено. «Садись, пока я не передумал умирать»."
    if node == 35 and "ask" in facts:
        text = "Дарья поворачивает стрелу красным узлом к свету. «Теперь говори»."
    if node>36 and scene:text=village312.prose(node,facts,text)
    ending=None
    if node==0:
        ending=village314.ending(facts)
        title=ending["title"];text=ending["text"]+"\n\n"+ending["echo"]+"\n"+"\n".join(village314.epilogue(facts))
    return dict(enabled=True, revision=len(path), scene=node, paused=not scene and node!=0,ending=ending,
                title=title, text=text, journal=journal,
                choices=[dict(id=o["id"], label=o["label"]) for o in options(node, facts,version,limit)])


def version_of(char):return ((char.narrative or {}).get(KEY) or {}).get("version",1)

async def character_view(db,char):
    raw=char.narrative or {}
    if settings.app_env.strip().lower()=='production' and not village588.readable(raw):return {"enabled":False}
    if village316.enabled(raw) and not village316.known(raw):return {"enabled":False}
    version=version_of(char)
    limit=village312.limit(raw)
    saved=(char.narrative or {}).get(KEY,{})
    result=view(history(char),version,limit,replay_limit=max(limit,int(saved.get("edition",36))))
    result["economy"]=version==2
    result["naturalAdmission"]=village316.enabled(raw)
    result["economyAvailable"]=village301.enabled(raw) and (not result["revision"] or (version==1 and 36<result["scene"]<=limit))
    result["requiresEconomy"]=version==1 and (36<result["scene"]<=limit or (village316.enabled(raw) and not result["revision"]))
    if version==2:
        ledger=(char.narrative or {}).get(village301.KEY,{})
        for action,j in zip(history(char),result["journal"]):
            j["receipt"]=ledger.get("receipts",{}).get(action)
        result["obligations"]=list(ledger.get("obligations",{}))
        if village301.enabled(raw) and not fate201.away(char.narrative):
            items=await custody201.owned_items_for_custody(db,char,lock=False)
            held=await custody201.load_custody(db,char,lock=False)
            from app.domains.world import fate200
            items=fate200.available_items(char,{"custody":held},items)
            gifts=village301.giftable(items);ration=village301.ration_count(items)
            result["choices"]=[c for c in result["choices"] if (c["id"]!=village301.GIFT or gifts) and (c["id"] not in (village301.RATION,"DV-033.02") or ration)]
            for c in result["choices"]:
                if c["id"]==village301.GIFT:c["items"]=[{"id":str(i.id),"label":f"Лапти · {i.durability}/{i.max_durability}"} for i in gifts]
        else:result["choices"]=[]
    result["realAdventure"]=village300.enabled(raw)
    mark=(char.narrative or {}).get(village300.KEY)
    result["choices"]=[c for c in result["choices"] if not c["id"].endswith(village331.EXIT_SUFFIX)]
    if mark:
        result["custody"]={"active":bool(((char.narrative or {}).get(fate201.PRESENCE) or {}).get("village300")),"count":mark["count"]}
        if receipt:=await village300.public_receipt(db,char,mark):
            result["custody"]["receipt324"]=receipt
        if village331.native(mark):result["custody"]["history331"]=mark.get("history331",[])
        if result["custody"]["active"]:result["choices"]=[]
        elif 73<=result["scene"]<=84:
            result["custody"]["resolved"]=True
            if village331.native(mark):
                result["text"]="Плен действительно завершился. Продолжи дорогу после фактического исхода; не нужно разыгрывать наказание заново."
                result["choices"]=[{"id":village331.exit_id(result["scene"]),"label":"Продолжить после освобождения"}] if mark.get("released") else []
            else:result["text"]="Острог остался позади. Это восстановление местной истории, не повторный арест или возврат вещей. "+result["text"]
    elif result["scene"]==73 and limit>=84:
        result["requiresCustody"]=True
        result["choices"]=[]
    for choice in result["choices"]:
        choice_id=choice["id"]
        if village300.enabled(raw) and village300.source(choice_id,raw) is not None:
            choice["confirmAdventure"]=True
    if version==2 and (char.narrative or {}).get(village315.KEY) and not village315.enabled(raw):
        result["choices"]=[c for c in result["choices"] if c["id"] not in village315.USE and c["id"] not in village315.SOURCE.values()]
    if version==2 and village315.enabled(raw):
        result["keepsakes"]=await village315.public(db,char,history(char))
        available={x["key"] for x in result["keepsakes"] if x["present"] and x["durability"]>0}
        result["choices"]=[c for c in result["choices"] if village315.USE.get(c["id"]) is None or village315.USE[c["id"]] in available]
    if life153.spirit(char.narrative):
        result["choices"]=[]
        result["requiresCustody"]=False
        result["spirit324"]=True
    return result

def enabled(raw=None):
    if settings.app_env.strip().lower()=='production':return village588.readable(raw)
    return settings.enable_village299 and settings.app_env in ("development", "test", "staging")


def history(char):
    saved = (char.narrative or {}).get(KEY, {"version":1,"path":[]})
    if not isinstance(saved, dict) or saved.get("version") not in (1,2) or not isinstance(saved.get("path"), list):
        raise HTTPException(409, "Незнакомая редакция записи. Путь сохранён.")
    return saved["path"]


@router.get("")
async def read(response: Response, user_id: uuid.UUID = UserId, db: AsyncSession = Database):
    response.headers["Cache-Control"] = "private, no-store"
    if settings.app_env.strip().lower()!='production' and not enabled():return {"enabled":False}
    char=await load_character(db,user_id)
    if not enabled(char.narrative):return {"enabled":False}
    return await character_view(db,char)


@router.post("")
async def turn(body: Turn, response: Response, user_id: uuid.UUID = UserId, db: AsyncSession = Database):
    response.headers["Cache-Control"] = "private, no-store"
    if settings.app_env.strip().lower()!='production' and not enabled():raise HTTPException(409,"История приостановлена.")
    if settings.app_env.strip().lower()=='production' or body.enter_adventure or body.enter_economy or village301.enabled():
        hut_id=await db.scalar(select(Character.hut_id).where(Character.user_id==user_id))
        if not hut_id or not await db.get(Hut,hut_id,with_for_update=True):
            raise HTTPException(409,"Изба недоступна")
    char = await load_character(db, user_id, lock=True, allow_fate201=True, allow_sleep251=True)
    raw=char.narrative or {}
    if not enabled(raw):raise HTTPException(409,"История приостановлена.")
    path = history(char)
    if village316.enabled(raw) and not village316.known(char.narrative or {}):
        raise HTTPException(409,"Этот путь ещё не встречался.")
    if village316.enabled(raw) and not path and not body.enter_economy:
        raise HTTPException(409,"Сначала подтверди путь действующего героя.")
    if body.revision < len(path) and path[body.revision] == body.action:
        if version_of(char)==2:
            receipt=(char.narrative or {}).get(village301.KEY,{}).get("receipts",{}).get(body.action,{})
            if receipt.get("selected")!=body.item_uuid:raise HTTPException(409,"Команда не совпадает")
        return await character_view(db,char)
    if body.revision != len(path):
        raise HTTPException(409, "Запись изменилась. Открой её заново.")
    life153.ensure_alive(char.narrative)
    fate201.ensure_not_away(char)
    fate201.require_awake251(char)
    version=version_of(char)
    limit=village312.limit(raw)
    saved=(char.narrative or {}).get(KEY,{})
    replay_limit=max(limit,int(saved.get("edition",36)))
    node,facts,_=replay(path,version,replay_limit)
    if body.enter_economy:
        if (path and not (version==1 and 36<node<=limit)) or not village301.enabled(raw):raise HTTPException(409,"Нельзя изменить редакцию начатого пути")
        version=2
    if node>36 and (node>limit or version!=2):
        raise HTTPException(409,"Продолжение требует согласия действующего героя или временно закрыто.")
    mark=(char.narrative or {}).get(village300.KEY)
    native_exit=body.action.endswith(village331.EXIT_SUFFIX)
    if native_exit and not (village331.native(mark) and mark.get("released") and 73<=node<=84 and body.action==village331.exit_id(node)):
        raise HTTPException(409,"Настоящий плен не завершён.")
    if 73<=node<=84 and village331.native(mark) and not native_exit:
        raise HTTPException(409,"Эти решения принимаются в настоящем остроге.")
    updated = [*path, body.action]
    result = view(updated,version,limit,replay_limit=replay_limit)
    if node==73 and limit>=84 and not (char.narrative or {}).get(village300.KEY):
        raise HTTPException(409,"Сначала явно продолжи настоящий плен.")
    taking = village300.source(body.action,raw) is not None and village300.enabled(raw)
    if body.enter_adventure != taking:
        raise HTTPException(409, "Подтверди переход из записи в настоящее предание.")
    if version==2:
        try:await village301.apply(db,char,body.action,body.item_uuid,late=node>36)
        except (fate201.RuleError,custody201.CustodyError):raise HTTPException(409,"Не хватает припасов или герой занят.")
    elif body.item_uuid is not None:raise HTTPException(409,"Вещь не требуется")
    if version==2 and (char.narrative or {}).get(village315.KEY) and not village315.enabled(raw) and (body.action in village315.USE or body.action in village315.SOURCE.values()):
        raise HTTPException(409,"Памятная вещь временно недоступна.")
    if version==2 and village315.enabled(raw):
        await village315.apply(db,char,body.action,updated)
    if result["scene"]==0:
        await village314.finish(db,char,body.action,replay(updated,version,replay_limit)[1])
    if taking:
        try:
            await village300.enter(db,char,node,body.action,len(updated))
        except (fate201.RuleError,custody201.CustodyError):
            raise HTTPException(409,"Продолжить сейчас нельзя. Путь сохранён.")
    next_saved=dict(version=version,path=updated)
    if node>36 or saved.get("edition"):next_saved["edition"]=max(int(saved.get("edition",36)),node)
    char.narrative = {**(char.narrative or {}), KEY: next_saved}
    await db.commit()
    if taking: await publish_resident(db,char)
    return await character_view(db,char)


class ResumeCustody(BaseModel):
    model_config=ConfigDict(extra="forbid",strict=True)
    revision:int=Field(ge=0,le=512)

@router.post("/custody")
async def resume_custody(body:ResumeCustody,response:Response,user_id:uuid.UUID=UserId,db:AsyncSession=Database):
    response.headers["Cache-Control"]="private, no-store"
    if settings.app_env.strip().lower()!='production' and village312.limit()<84:raise HTTPException(409,"Путь пока закрыт.")
    hut_id=await db.scalar(select(Character.hut_id).where(Character.user_id==user_id))
    if not hut_id or not await db.get(Hut,hut_id,with_for_update=True):raise HTTPException(409,"Изба недоступна")
    char=await load_character(db,user_id,lock=True,allow_fate201=True)
    raw=char.narrative or {}
    if not enabled(raw) or village312.limit(raw)<84:raise HTTPException(409,"Путь пока закрыт.")
    path=history(char);version=version_of(char)
    if len(path)!=body.revision or not path or replay(path,version,84)[0]!=73:
        raise HTTPException(409,"Запись изменилась.")
    if (char.narrative or {}).get(village300.KEY):return await character_view(db,char)
    source=village300.source(path[-1],raw)
    if source is None:raise HTTPException(409,"Неизвестная дорога к острогу")
    try:await village300.enter(db,char,source,path[-1],len(path))
    except (fate201.RuleError,custody201.CustodyError):raise HTTPException(409,"Продолжить сейчас нельзя.")
    await db.commit()
    await publish_resident(db,char)
    return await character_view(db,char)


class RecoverKeepsake(BaseModel):
    model_config=ConfigDict(extra="forbid",strict=True)
    key:str=Field(min_length=1,max_length=16)
    revision:int=Field(ge=0,le=512)

@router.post("/keepsake")
async def recover_keepsake(body:RecoverKeepsake,response:Response,user_id:uuid.UUID=UserId,db:AsyncSession=Database):
    response.headers["Cache-Control"]="private, no-store"
    if settings.app_env.strip().lower()!='production' and not village315.enabled():raise HTTPException(409,"Предание закрыто.")
    hut_id=await db.scalar(select(Character.hut_id).where(Character.user_id==user_id))
    if not hut_id or not await db.get(Hut,hut_id,with_for_update=True):raise HTTPException(409,"Изба недоступна")
    char=await load_character(db,user_id,lock=True)
    if not enabled(char.narrative) or not village315.enabled(char.narrative):raise HTTPException(409,"Предание закрыто.")
    path=history(char)
    if len(path)!=body.revision or version_of(char)!=2:raise HTTPException(409,"Запись изменилась.")
    st=await fate201.read_state(db,char,lock=True)
    if fate201.active(st.get("run")) or not fate201.admission(char,None,fate201.STORY):
        raise HTTPException(409,"Сначала вернись к очагу.")
    await village315.obtain(db,char,body.key,path,recovery=True)
    await db.commit()
    return await character_view(db,char)
