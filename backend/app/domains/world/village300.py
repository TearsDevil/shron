"""Explicit journal-to-native-tale admission. No synthetic edge or road credit."""
import time
from sqlalchemy import text
from app.core.config import settings
from app.models.game import CharacterStatus
from app.domains.world import fate201, fate200, custody201, life153, wisdom266

ENTRIES = {"DV-015.02": 15, "DV-018.04": 18}
LATE_ENTRIES={"DV-040.R309-03":40,"DV-070.R309-04":70,"DV-072.R309-02":72}

def source(action,raw=None):
    if action in ENTRIES:return ENTRIES[action]
    from app.domains.world import village312
    return LATE_ENTRIES.get(action) if village312.limit(raw)>=84 else None
KEY = "village300"

def enabled(raw=None):
    from . import village588
    if settings.app_env.strip().lower()=='production':return village588.pinned(raw)
    return settings.enable_village300 and settings.enable_village299 and settings.app_env in ("development","test","staging")

async def enter(db, char, node, action, revision):
    from app.domains.world import coop156
    from app.domains.combat import coop_battle157
    if not enabled(char.narrative) or source(action,char.narrative)!=node or not life153.enabled():
        fate201.fail("Этот путь пока закрыт")
    if (char.narrative or {}).get(KEY):fate201.fail("Плен уже записан")
    fate201.secret()
    state=await fate201.read_state(db,char,lock=True)
    if fate201.active(state.get("run")) or fate201.away(char.narrative):
        fate201.fail("Сначала заверши текущее предание")
    state,_=fate201.select_story(state,fate201.STORY)
    if not fate201.admission(char,None,fate201.STORY):
        fate201.fail("Продолжить можно у очага, когда герой свободен")
    for table, lookup in (("shron_coop_actor156",coop156.actor_live),("shron_coop_battle_actor157",coop_battle157.actor_live)):
        if await db.scalar(text(f"SELECT to_regclass('public.{table}') IS NOT NULL")):
            actor=await lookup(db,char.id)
            if actor and actor["expires_at"]>int(time.time()):fate201.fail("Сначала заверши совместное дело")
    life153.ensure_alive(char.narrative)
    items=await custody201.owned_items_for_custody(db,char,lock=True)
    held=await custody201.load_custody(db,char,lock=True)
    run=fate201.init_run(char,state.get("run"),held,fate201.STORY)
    run.update(stage="S02",ending=None,observed=[])
    # Existing linked-custody presence also drives the reconnect UI. The
    # provenance says DV, never an invented ADV_164 or edge/return-summary.
    run["custodyOrigin286"]={"story":"DV","stage":"DV-073","choice":action,"revision":revision}
    prior=state.get("run")
    if prior and prior.get("ending") and not fate201.active(prior):
        # This is a new DV custody admission, not a retry of the old Wolf
        # tale. Keep exactly one inactive prior run within the native bridge.
        run["custodyOrigin286"]["savedWolf321"]=fate201.stored_run(prior)
    from app.domains.world import village331
    pinned=village331.enabled(char.narrative)
    if pinned:
        from app.api import village299
        path=list(village299.history(char))
        if not path or path[-1]!=action:path.append(action)
        _,facts,_=village299.replay(path,village299.version_of(char),max(84,village299.version_of(char)))
        village331.seed(run,facts,fate201.catalogue())
        run["custodyOrigin286"]["native331"]=True
    before={k:v.get("state") for k,v in held.items()}
    count=fate200.capture_items(char,run,items)
    captured=sorted(k for k,v in run["custody"].items() if v["state"]=="held" and before.get(k)!="held")
    if len(captured)!=count:fate201.fail("Опись не совпадает с текущей конфискацией")
    await custody201.sync_custody(db,char,items,run["custody"])
    run["observed"]=[{"label":"Острог","text":f"Изъято вещей и стопок: {count}. Тебя привели на допрос."}]
    char.status=CharacterStatus.EXPEDITION
    state["revision"]+=1
    await fate201.save_state(db,char,state,run)
    raw=dict(char.narrative or {})
    wisdom266.mark(raw,"custody286")
    raw[KEY]={"run":run["id"],"choice":action,"revision":revision,"count":count,"captured324":captured}
    if pinned:raw[KEY]["native331"]=True
    char.narrative=raw
    return count


async def public_receipt(db,char,mark):
    """Read only the UUIDs actually captured by this entry, never old claims."""
    if "captured324" not in mark:return None
    rows=await custody201.load_custody(db,char,lock=False)
    items=await custody201.owned_items_for_custody(db,char,lock=False)
    names={str(i.id):(i.genetics or {}).get("custom_name") or i.template_code for i in items}
    entries=[]
    for uid in mark["captured324"]:
        row=rows.get(uid)
        if row:
            entries.append(dict(id=uid,name=names.get(uid,row["code"]),quantity=row["quantity"],state=row["state"]))
        else:
            # Do not infer a refund from absence (old row may have been disposed of legitimately).
            entries.append(dict(id=uid,name=names.get(uid,"Строка описи"),quantity=None,state="unknown"))
    from collections import Counter
    return dict(entries=entries,counts=dict(Counter(e["state"] for e in entries)),
                ending=mark.get("ending"),released=mark.get("released"))
