"""Private author continuation through the existing roadStories164 ledger."""
import json
from functools import lru_cache
from app.core.config import settings
from app.domains.world import felix212

FELIX = "ADV_325_FELIX_DEBT"
STATE = "roadStories164"

def load(stage):
    return _load(settings.game_data_dir,stage)

@lru_cache(maxsize=16)
def _load(root,stage):
    path=root / f"road_stories_{stage}t.json"
    if not path.exists(): return {}
    return {s["id"]:s for s in json.loads(path.read_text(encoding="utf8"))["stories"]}

def catalogue(raw):
    from app.domains.world import campaign396,progression222
    ledger=raw.get(STATE) or {}
    return {k:s for stage in (325,326,327,328,329,332,333,334,336,341,349,350,353,354,355,356,357,358,359,364,365,366)
            if getattr(settings,f"enable_author{stage}t",False) or stage==364 and progression222.pilot(raw) or any(k.startswith(f"ADV_{stage}_") for k in ledger) or (stage==353 and campaign396.continuation(raw,"ADV_353_COPY")) or (stage==357 and campaign396.continuation(raw,"ADV_357_CARE"))
            for k,s in load(stage).items()
            if getattr(settings,f"enable_author{stage}t",False) or k in ledger or campaign396.continuation(raw,k) or stage==364 and progression222.pilot(raw)}

def eligible(raw,story,edge):
    stage=story.get("author323t")
    if not stage: return True
    saved=(raw.get(STATE) or {}).get(story["id"],{})
    if stage==365:
        from app.domains.world import aftermath365
        return bool((saved.get("stage") or settings.enable_author365t) and aftermath365.eligible(raw,story,edge))
    if saved.get("stage"): return True
    from app.domains.world import campaign396,progression222
    if saved.get("lastEnding") or not (getattr(settings,f"enable_author{stage}t",False) or campaign396.continuation(raw,story["id"]) or stage==364 and progression222.pilot(raw)): return False
    if stage==366:
        from app.domains.world import raid366
        return raid366.eligible(raw,story,edge)
    if stage==364:
        from app.domains.world import regional364
        return regional364.eligible(raw,story,edge)
    if story.get("campaign396"):
        from app.domains.world import campaign396
        return campaign396.eligible(raw,story,edge)
    if stage==350:
        from app.domains.world import cargo350
        return cargo350.witnessed(raw)
    if stage==349:
        from app.domains.world import secrets349
        return secrets349.eligible(raw,story,edge)
    if stage==341:
        from app.domains.world import home341
        return home341.eligible(raw,story,edge)
    if stage==336:
        from app.domains.world import bread336
        return bread336.eligible(raw,story,edge)
    if stage==334:
        from app.domains.world import encounters334
        return encounters334.eligible(raw,story,edge) and (not story.get("authorNight") or (edge.get("adventureAir164") or {}).get("part")=="night")
    if stage==333:
        from app.domains.world import convoy333
        return convoy333.eligible(raw,story,edge)
    if story["id"]=="ADV_332_FELIX_WINTER":
        prev=(raw.get(STATE) or {}).get(FELIX,{})
        return bool(prev.get("lastEnding")=="F14" or any(o.get("status")=="accepted" for o in prev.get("obligations332",{}).values()))
    if story["id"]==FELIX:
        f=felix212.read(raw)
        return bool(settings.enable_author332t or f["seen"] or f["dead"] or f["trust"] or f["grudges"])
    if story.get("authorNight") and (edge.get("adventureAir164") or {}).get("part")!="night": return False
    if gate:=story.get("authorGate"):
        if gate[1] not in ((raw.get(STATE) or {}).get(gate[0],{}).get("endings") or ()):return False
    if stage==327:
        from app.domains.world import tikhovodie268_region as r
        return r.admitted(raw,edge) and city_origin(raw) in {"mill","names","dry"}
    return True

def city_origin(raw):
    city=raw.get("tikhovodie268") or {}
    ending=(raw.get(STATE) or {}).get("ADV_268_TIKHOVODIE",{}).get("lastEnding")
    mapping={"END_268_MILL":"mill","END_268_NAMES":"names","END_268_DRY":"dry"}
    return mapping.get(ending) if ending in city.get("endingClaims",()) else None

def allowed(char,saved,req,edge=None):
    f=felix212.read(getattr(char,"narrative",None) or {})
    flags=set(saved.get("flags",()))
    if req=="RAID367_ENTRY":return settings.enable_author367t
    if req=="RAID367_RELEASED":return bool((saved.get("custody366") or {}).get("released"))
    if req.startswith("RAID366_EFFORT"):return char.stamina>=int(req.removeprefix("RAID366_EFFORT"))
    if req.startswith("REG364_EFFORT"):return char.stamina>=int(req.removeprefix("REG364_EFFORT"))
    if req.startswith("CAM396:"):
        from app.domains.world import campaign396
        return campaign396.allowed(char,saved,req.removeprefix("CAM396:"),edge or {})
    if req=="ALIVE": return not f["dead"]
    if req=="DEAD": return f["dead"]
    if req=="TRUST": return not f["dead"] and f["trust"]>0
    if req.startswith("NOT_"): return req[4:] not in flags
    if req=="PAYMENT": return "FLAG_MATCH" in flags
    if req=="RESCUE": return "FLAG_CONSENT" in flags and "FLAG_TRACE" in flags
    if req.startswith("PROF_"):
        from app.domains.crafting import mastery
        job=req[5:]
        return (getattr(char,"appearance",None) or {}).get("origin")==job or mastery.level(mastery.experience(char,job))>=2
    if req in ("DEBT332","METAL3","METAL1") or req.startswith("TOOL_"):
        from app.domains.world import felix332
        return felix332.allowed(saved,req,edge or {})
    if req.startswith("CARGO350_"):
        from app.domains.world import cargo350
        return cargo350.allowed(saved,edge or {},req)
    if req=="WOLF341":
        from app.domains.world import wolf341
        return wolf341.enabled()
    if req.startswith("PAY334_"):
        from app.domains.world import encounters334
        return encounters334.allowed(req,edge or {})
    if req=="CITY333" or req.startswith(("CONVOY_","PAY333_")):
        from app.domains.world import convoy333
        return convoy333.allowed(char,saved,req,edge or {})
    if req=="GRUDGE":return not f["dead"] and f["grudges"]>0
    if req=="ALDER": return (edge or {}).get("authorAlder327",0)>=1
    return False

def scene(raw,story,saved,scene,edge=None):
    if story.get("raid366"):
        from app.domains.world import raid366
        return raid366.scene(raw,story,saved,scene)
    if story.get("aftermath365"):
        from app.domains.world import aftermath365
        return aftermath365.scene(raw,story,saved,scene)
    if story.get("campaign396"):
        from app.domains.world import campaign396
        return campaign396.scene(raw,story,saved,scene,edge or {})
    if story.get("author323t")==333:
        from app.domains.world import convoy333
        return convoy333.scene(raw,story,saved,scene)
    if story["id"]!=FELIX: return scene
    from app.domains.world import felix332
    scene=felix332.choices(scene,saved,edge or {})
    f=felix212.read(raw)
    if f["dead"] and scene["id"]=="F01":
        return {**scene,"text":"Под свежей известью сохранилась старая бумага. «Разыскивается мешок соли. Носит сапоги. При людях представляется Феликсом»."}
    if scene["id"]=="F02":
        if f["dead"]:
            return {**scene,"text":"Хранитель описи дорожного сундука показывает запись: наградная лента с датой рейса. Имущества не выдаёт."}
        if not (f["seen"] or f["trust"] or f["grudges"]) and felix332.enabled(saved):
            return {**scene,"text":"Феликса у переправы нет. Писец знает дату рейса и может объяснить, где искать Варвару."}
        if f["trust"]>0:
            return {**scene,"text":scene["text"]+" Он признаётся, что тогда сбежал до пересчёта."}
        if f["grudges"]:
            return {**scene,"text":scene["text"]+" Он предлагает заплатить за уничтожение бумаги."}
    return scene

def resolve(raw,story,saved,choice):
    if story.get("aftermath365"):
        from app.domains.world import aftermath365
        return aftermath365.resolve(raw,story,saved,choice)
    if story.get("campaign396"):
        from app.domains.world import campaign396
        return campaign396.resolve(raw,story,saved,choice)
    if story.get("author323t")==336:saved["bread336"]=True
    if story.get("author323t") in (327,333) and settings.enable_author333t:
        saved["convoy333"]=True
        if story["id"]=="ADV_333_CONVOY" and "prep333" not in saved:
            from app.domains.world import convoy333
            saved["prep333"]=convoy333.plan(raw)
    if story["id"]==FELIX:
        from app.domains.world import felix332
        if felix332.enabled(saved):saved["debt332"]=True
        flags=set(saved.get("flags",()))
        if choice["id"].startswith("F05.") and "FLAG_POSTPONED" in flags:
            return {**choice,"next_scene":"F11"}
        if choice["id"].startswith("F05.") and "FLAG_AFTER_FERRY" in flags:
            return {**choice,"next_scene":"F07"}
        if choice["id"].startswith("F09.") and "FLAG_POSTPONED" in flags:
            return {**choice,"next_scene":"F11"}
    return choice

def start(raw,story,saved):
    if story.get("raid366"):
        from app.domains.world import raid366
        raid366.start(raw,story,saved)
    if story.get("aftermath365"):
        from app.domains.world import aftermath365
        aftermath365.start(raw,story,saved)
    if story.get("regional364"):
        from app.domains.world import regional364
        regional364.start(raw,story,saved)
    if story.get("campaign396"):
        from app.domains.world import campaign396
        campaign396.start(raw,story,saved)
    if story.get("author323t")==350:
        from app.domains.world import wisdom266
        wisdom266.mark(raw,"cargo350")
    if story.get("author323t") in (341,349,350,353,354,355,356,357,358,359) and story["region"]=="buffy245_hut": saved["home341Return"]=int(raw.get("journeys",0) or raw.get("road_count",0))
    if story.get("author323t")==336:saved["bread336"]=True
    if story.get("author323t")==333 or story.get("author323t")==327 and settings.enable_author333t:
        from app.domains.world import convoy333
        saved["convoy333"]=True
        if story["id"]==convoy333.ID:saved["prep333"]=convoy333.plan(raw)
    if story["id"] in (FELIX,"ADV_332_FELIX_WINTER") and settings.enable_author332t:saved["debt332"]=True
    if story.get("author323t")==327:
        origin=city_origin(raw)
        saved["stage"]={"mill":"T01","names":"T02","dry":"T03"}[origin]
        saved["origin327"]=origin

def refresh(items,edge):
    from app.models.game import ItemCategory
    edge["authorAlder327"]=sum(i.quantity for i in items if i.template_code=="tikh_alder" and i.category==ItemCategory.RESOURCE)

async def spend_alder(db,items,edge):
    from app.domains.world import survival as core, pack261
    from app.models.game import ItemCategory
    row=next((i for i in pack261.items_available(edge,items) if i.template_code=="tikh_alder" and i.category==ItemCategory.RESOURCE and i.quantity>0),None)
    core.check(row is not None,"Ольхи больше нет в дорожных припасах")
    row.quantity-=1
    core.journey_spend(edge,row.template_code,1)
    if not row.quantity: await db.delete(row)
    return "Из дорожных припасов потрачена одна тиховодская ольха."
