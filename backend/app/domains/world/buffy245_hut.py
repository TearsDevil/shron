"""Indoor admission for Buffy via the existing adventure164 engine.

The native edge slot reserves the character during a scene, but this is not
an expedition: no departure wear, discoveries, trips, auto-loot or travel XP.
All authored decisions, real inventory and receipts share the locked command
transaction. A closed admission flag still allows accepted stages to drain.
"""
from copy import deepcopy
import time
import math
from app.core.config import settings
from app.models.game import CharacterStatus
from app.domains.world import adventure164 as adv, first_evening224, state223, survival, weather130, decision_receipt163 as receipts, curse202, content232, adventure_art165

KEY = "buffyHut245"
OPEN = "buffy245:story"
REGION = "buffy245_hut"
HUT_IDS = tuple("ADV_232_BUFFY_" + root for root in ("MEET", "HOUSE", "COURT"))
CUES = {HUT_IDS[0]: "Присмотреться к кошке у очага", HUT_IDS[1]: "Осмотреть люк, у которого сидит Баффи", HUT_IDS[2]: "Узнать, из-за чего шум у печи"}


def current_edge(raw):
    edge = (raw or {}).get("edge") or {}
    return edge if edge.get(KEY) is True else None


def home_ready(char, raw,rooms=("izba",)):
    if (getattr(char,"onboarding_step",0)<5 or char.hp<=0 or raw.get("edge")
        or (raw.get("room") or char.room_location) not in rooms
        or char.status not in {CharacterStatus.IDLE,CharacterStatus.INFIRMARY}
        or not state223.at_home(char) or raw.get("arrive_at",0)>time.time()):
        return None
    if not content232.ready_hero(char,raw):
        return None
    if not (first_evening224.outing_returned(raw) or raw.get("journeys",0)>0 or raw.get("road_count",0)>0):
        return None
    return True

def offer(char,raw):
    from app.domains.world import buffy245_stories
    if not home_ready(char,raw):return None
    stories=adv.catalogue(raw)
    # The resumable story always takes precedence over new home encounters.
    candidates = [stories[id] for id in HUT_IDS if id in stories]
    for story in candidates:
        saved=adv.progress(raw,story["id"])
        if saved.get("stage") and not saved.get("awaitRest245") and buffy245_stories.eligible(raw,story):
            return story
    if not settings.enable_buffy245 or not settings.enable_road_content232 or not adv.enabled():
        return None
    for story in candidates:
        saved=adv.progress(raw,story["id"])
        if story["id"]==HUT_IDS[1]:
            from app.domains.world.navigation_030 import LIVING_IZBA_NAVMESH
            if math.dist(raw.get("position",[185,765]),LIVING_IZBA_NAVMESH.waypoints["wp_hatch_stand"])>90:
                continue
        if story["id"]==HUT_IDS[2] and raw.get("journeys",0)<=adv.progress(raw,HUT_IDS[0]).get("lastTurn",0):
            continue
        if not saved.get("firstSeenAt") and not saved.get("endings") and buffy245_stories.eligible(raw,story):
            return story
    return None


def public_offer(char, raw):
    story = offer(char,raw)
    if not story:
        return None
    return {"id":OPEN,"name":"Продолжить разговор с Баффи" if adv.progress(raw,story["id"]).get("stage") else CUES[story["id"]]}


def present(char, edge):
    """Use native story art and button/receipt projection, not a second UI."""
    visible=dict(area="overgrown_edge",visited=[],bag={},notice=edge.get("notice",""),sick=False,stock=edge.get("stock",{}),
        phase=edge.get("phase","day"),scene="forest_camp",hp=char.hp,energy=char.stamina,title="Изба · Баффи",exhausted=True,
        buffyHut245=True)
    if current:=adv.current(char.narrative,edge,REGION):
        visible["event"],visible["adventure164"]=adv.present(char,edge,current)
        visible["title"]=current[0]["title"]
        visible["notice"]=""
    if receipt:=edge.get(receipts.KEY):
        visible[receipts.KEY]=adventure_art165.project_receipt(receipt)
    return visible


async def command(db,char,action):
    from app.domains.world import decision_memory196 as memory196, coop156
    from app.domains.combat import coop_battle157
    from app.domains.combat.service import grant_item_to_character
    raw=deepcopy(char.narrative or {})
    edge=current_edge(raw)
    if not edge:
        from app.domains.world import home341
        survival.check(action in (OPEN,home341.OPEN),"Нет доступной встречи")
        story=home341.offer(char,raw) if action==home341.OPEN else offer(char,raw)
        survival.check(story is not None,"Баффи сейчас занята своими делами")
        coop=await coop156.actor_live(db,char.id) if coop156.stories() else None
        survival.check(not await coop_battle157.active(db,char.id) and not (coop and coop["status"]=="active" and coop["expires_at"]>coop156.clock()),"Сначала заверши совместное приключение")
        items=await survival.inventory(db,char)
        from app.domains.hut.service import compute_msk_cycle
        edge=dict(area="overgrown_edge",phase=compute_msk_cycle()[0].value.lower(),visited=[],bag={},event=None,notice="",stock=survival.stock(items),
                  buffyHut245=True,stories164=True,adventureAir164=weather130.conditions().public(),wounds=0)
        adv.refresh(curse202.suppress_weapon(char,items),edge)
        adv.start_scene(char,raw,edge,story)
        if story.get("campaign396"):
            from app.models.game import Hut
            from app.domains.hut import hearth
            hut=await db.get(Hut,char.hut_id)
            edge["campaign396Hearth"]=bool(hut and hearth.public(hut.world_flags or {},int(time.time()))["state"] in ("burning","dying"))
            from app.models.game import HutRoom
            from sqlalchemy import select
            edge["campaign396Bench"]=bool(await db.scalar(select(HutRoom.id).where(HutRoom.hut_id==char.hut_id,HutRoom.room_code=="cellar_1",HutRoom.is_unlocked.is_(True)))) and (raw.get("room") or char.room_location)=="cellar_1"
            adv.refresh(curse202.suppress_weapon(char,items),edge)
        raw["edge"]=edge
        survival.interrupt_bed_sleep(raw)
        state223.reset_anchor(raw,int(time.time()))
    elif action in {"home","retreat"}:
        # No finish() call: this is an indoor conversation, not a journey.
        if edge.get(adv.SCENE):
            adv.retreat(raw,edge)
        raw["edge"]=None
        state223.reset_anchor(raw,int(time.time()))
    else:
        survival.check(action.startswith(adv.PREFIX) and not action.startswith(adv.OPEN),"Сначала закончи разговор или отойди")
        opened=adv.current(raw,edge,REGION)
        survival.check(opened is not None,"Разговор уже закончился")
        items=await survival.inventory(db,char)
        adv.refresh(curse202.suppress_weapon(char,items),edge)
        event,_=adv.present(char,edge,opened)
        context=receipts.locate({"event":event},action)
        survival.check(context is not None,"Такого решения сейчас нет")
        before=receipts.capture(char,edge,items)
        edge.pop(receipts.KEY,None)
        await adv.choose(db,char,raw,edge,REGION,action,items)
        # Native authored rewards land in the edge bag on roads. At home the
        # same items enter the actual character inventory immediately, once.
        for code,row in tuple(edge.get("bag",{}).items()):
            if row.get("qty",0)>0:
                await grant_item_to_character(db,char.id,char.hut_id,code,row["category"],row["qty"],row["name"])
        edge["bag"]={}
        await db.flush()
        rows=await survival.inventory(db,char)
        after=receipts.capture(char,edge,rows)
        result=receipts.create(raw.get("revision",0)+1,context,before,after,edge.pop(receipts.PROSE,None) or edge.get("notice",""))
        if ending:=edge.pop(adv.ENDING_RECEIPT,None):
            result["endingId"]=ending
        edge[receipts.KEY]=result
        if memory196.enabled():
            story,saved,scene=opened
            await memory196.record(db,char,scope="home341" if story["id"].startswith(("ADV_341_","ADV_349_")) else "buffy245",location_id="izba",location_label="Изба",story_id=story["id"],story_label=story["title"],
                stage_id=scene["id"],stage_label=scene["title"],decision_id=action,decision_label=context["choice"],result=result["text"],changes=result["changes"],source=f"buffy245:{raw.get('revision',0)+1}")
    raw.update(resident=True,revision=raw.get("revision",0)+1)
    char.narrative=raw
    await db.commit()
