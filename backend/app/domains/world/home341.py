"""One incidental home encounter per actual road return, in existing indoor engine."""
from app.core.config import settings
from app.domains.world import adventure164 as adv,author323t,buffy245,fate201
OPEN="home341:story"
PREFIX="ADV_341_"
REGION="buffy245_hut"
def eligible(raw,story,edge=None):
    if story["id"]==PREFIX+"A344_06":
        return bool({"FLAG_HELP","FLAG_WITNESS"}&set((raw.get(adv.STATE) or {}).get("ADV_329_AGLAYA",{}).get("lastFlags227",())))
    if story["id"]==PREFIX+"SECRET_02":
        # Only a known cat and an actual saved, released native custody tale.
        p=raw.get(fate201.PRESENCE) or {}
        bread=(raw.get("roadStories164") or {}).get("ADV_336_BREAD",{})
        actual_released=(raw.get("village300") or {}).get("released") is True or "FLAG_ARREST" in (bread.get("lastFlags227") or bread.get("flags") or ())
        return buffy245.acquainted(raw) and bool(not p.get("active") and actual_released)
    return True
def offer(char,raw):
    from app.domains.world import buffy245_hut
    rows=raw.get(adv.STATE) or {}
    cellar=(rows.get("ADV_355_CAMPAIGN") or {}).get("stage")=="H3"
    if cellar:
        if not buffy245_hut.home_ready(char,raw,rooms=("cellar_1",)):return None
        from app.domains.world import floor172
        from app.domains.world.navigation_030 import DEFAULT_CELLAR_1_NAVMESH
        if not floor172.at(char,"wp_workbench",DEFAULT_CELLAR_1_NAVMESH):return None
    elif not buffy245_hut.home_ready(char,raw):return None
    stories={**author323t.load(341),**{k:s for k,s in author323t.load(349).items() if s["region"]==REGION and (settings.enable_author349t or k in rows)}}
    from app.domains.world import campaign396
    stories.update({k:s for stage in campaign396.STAGES for k,s in author323t.load(stage).items() if s["region"]==REGION and (getattr(settings,f"enable_author{stage}t",False) or k in rows or campaign396.continuation(raw,k))})
    if cellar:return stories.get("ADV_355_CAMPAIGN")
    for k in stories:
        if rows.get(k,{}).get("stage"):
            if k in ("ADV_356_CAMPAIGN","ADV_357_CARE") and not campaign396.eligible(raw,stories[k],{}):continue
            return stories[k]
    if not (settings.enable_author341t or settings.enable_author349t or any(getattr(settings,f"enable_author{k}t",False) for k in campaign396.STAGES) or any(campaign396.continuation(raw,k) for k in stories)) or not adv.enabled():return None
    turn=int(raw.get("journeys",0) or raw.get("road_count",0))
    if not turn or any(row.get("home341Return",0)>=turn for k,row in rows.items() if k.startswith((PREFIX,"ADV_349_")) or k in stories):return None
    return next((s for k,s in stories.items() if not rows.get(k,{}).get("firstSeenAt") and author323t.eligible(raw,s,{})),None)
def public_offer(char,raw):
    if s:=offer(char,raw):return {"id":OPEN,"name":"Продолжить встречу" if adv.progress(raw,s["id"]).get("stage") else s["cue232"]}
    return None
