"""Exact earned keepsakes: native Item rows, protected personal UUID, no combat stats."""
from copy import deepcopy
import uuid
from sqlalchemy import select,text
from app.models.game import Item,ItemCategory,ItemRarity
from app.core.config import settings
from app.domains.world import fate201,life153,custody201,village312,village301,wisdom266

KEY="village315"
SOURCE={"clasp":"DV-088.R309-01","flute":"DV-075.R309-01","steed":"DV-098.R309-02","discs":"DV-101.R309-01"}
USE={"DV-106.R309-01":"clasp","DV-079.R309-01":"flute","DV-111.R309-01":"flute",
     "DV-115.R309-01":"flute","DV-118.R309-01":"steed"}
MAX={"clasp":3,"flute":3,"steed":1,"discs":1}
WEAR={"DV-106.R309-01","DV-079.R309-01","DV-111.R309-01","DV-115.R309-01"}
def enabled(raw=None):
    if settings.app_env.strip().lower()=='production':return village312.limit(raw)>=120
    return settings.enable_village315 and village312.limit()>=120
def code(key):return "story_dv315_"+key
def ident(char,key):return uuid.uuid5(char.id,"village315:"+key)
def name(key):return village312.edition()["items"][key][0]
def genes(char,key,claim):
    return {"custom_name":name(key),"unique":True,"storyReward":True,"protected":True,
            "village315":{"source":SOURCE[key],"creator":{"clasp":"Неизвестный мастер деревни","flute":"Ерёма и герой","steed":"Тишка и герой","discs":"Ермолай и герой"}[key],"holder":str(char.id),"history":list(claim["history"])}}

async def obtain(db,char,key,path,*,recovery=False):
    if not enabled(char.narrative) or key not in SOURCE or SOURCE[key] not in path:
        fate201.fail("Эта вещь не заслужена.")
    life153.ensure_alive(char.narrative)
    raw=deepcopy(char.narrative or {})
    claims=raw.setdefault(KEY,{})
    uid=ident(char,key)
    rows=await custody201.owned_items_for_custody(db,char,lock=True)
    held=await custody201.load_custody(db,char,lock=True)
    item=next((x for x in rows if x.id==uid),None)
    if any(x.template_code==code(key) and x.id!=uid for x in rows):fate201.fail("Опись вещи не совпала.")
    if str(uid) in held and held[str(uid)]["state"] in custody201.BLOCKED:fate201.fail("Вещь числится в описи.")
    claim=claims.get(key)
    if claim and claim["uuid"]!=str(uid):fate201.fail("Опись вещи не совпала.")
    if item:
        if item.template_code!=code(key) or item.category!=ItemCategory.QUEST or item.quantity!=1 or not claim:
            fate201.fail("Опись вещи не совпала.")
        return item,False
    # Global UUID check via a minimal scalar SQL query (no read of other inventory).
    if await db.scalar(text("SELECT EXISTS(SELECT 1 FROM items WHERE id=:i)"),{"i":uid}):
        fate201.fail("Вещь принадлежит другой описи.")
    if claim is None:
        claim={"uuid":str(uid),"durability":MAX[key],"history":[SOURCE[key]]}
        claims[key]=claim
    elif not recovery:fate201.fail("Вещь уже была получена.")
    else:claim["history"].append("recovered")
    from app.domains.world.mire063 import CARRY_LIMIT
    if sum(x.quantity>0 and not x.equipped_slot and held.get(str(x.id),{}).get("state") not in custody201.BLOCKED for x in rows)>=CARRY_LIMIT:
        if recovery:fate201.fail("Освободи место в сумке.")
        claim["history"].append("awaiting_space")
        char.narrative=raw
        return None,False
    item=Item(id=uid,owner_char_id=char.id,hut_id=char.hut_id,template_code=code(key),
              category=ItemCategory.QUEST,quantity=1,rarity=ItemRarity.MYTHIC,durability=claim["durability"],
              max_durability=MAX[key],quality_score=50,genetics=genes(char,key,claim))
    db.add(item);await db.flush()
    wisdom266.mark(raw,"village315")
    char.narrative=raw
    return item,True

async def apply(db,char,action,path):
    src=next((k for k,a in SOURCE.items() if a==action),None)
    if src:
        item,created=await obtain(db,char,src,path)
        if not item:
            raw=deepcopy(char.narrative);raw[village301.KEY]["receipts"][action]["prose"]+=" В сумке нет места. Забери памятную вещь у очага.";char.narrative=raw
        elif created:
            raw=deepcopy(char.narrative)
            raw[village301.KEY]["receipts"][action]["items"].append({"name":name(src),"delta":1,"uuid":str(item.id)})
            char.narrative=raw
    key=USE.get(action)
    if action in ("DV-120.R309-01","DV-120.R309-02") and SOURCE["discs"] in path:
        raw=deepcopy(char.narrative or {});claim=raw.get(KEY,{}).get("discs")
        item=await db.scalar(select(Item).where(Item.id==ident(char,"discs"),Item.owner_char_id==char.id).with_for_update())
        if claim and item and "epilogue" not in claim["history"]:
            claim["history"].append("epilogue");item.genetics=genes(char,"discs",claim);char.narrative=raw
    if key:
        raw=deepcopy(char.narrative or {})
        claim=raw.get(KEY,{}).get(key)
        if not claim:fate201.fail("Сначала восстанови памятную вещь.")
        item=await db.scalar(select(Item).where(Item.id==ident(char,key),Item.owner_char_id==char.id,Item.hut_id==char.hut_id).with_for_update())
        if not item or item.template_code!=code(key) or item.category!=ItemCategory.QUEST or item.quantity!=1 or item.durability<=0:fate201.fail("Памятная вещь недоступна.")
        if action in claim["history"]:fate201.fail("Вещь уже применена.")
        claim["history"].append(action)
        if action in WEAR:
            item.durability-=1;claim["durability"]=item.durability
            raw[village301.KEY]["receipts"][action]["wear"].append({"name":name(key),"delta":-1,"uuid":str(item.id)})
        item.genetics=genes(char,key,claim)
        char.narrative=raw

async def public(db,char,path):
    out=[];claims=(char.narrative or {}).get(KEY,{})
    labels={o["id"]:o["label"] for n in village312.edition()["nodes"].values() for o in n["opts"]}
    labels.update(recovered="Восстановлена по записи",awaiting_space="Оставлена до освобождения места",epilogue="Звон в послесловии")
    for k,source in SOURCE.items():
        if source not in path:continue
        item=await db.scalar(select(Item).where(Item.id==ident(char,k),Item.owner_char_id==char.id,Item.hut_id==char.hut_id))
        claim=claims.get(k,{})
        out.append({"key":k,"code":code(k),"name":name(k),"present":bool(item),"durability":item.durability if item else claim.get("durability",0),"max":MAX[k],"history":[labels[x] for x in claim.get("history",[]) if x in labels],"description":village312.edition()["items"][k][1]})
    return out
