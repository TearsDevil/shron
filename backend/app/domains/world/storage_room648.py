"""Closed separate workshop room on the native 540x960 room/walk contract.

No duplicate inventory, stock or workbench rank. Lazy HutRoom registration on
authorized entry; old saved rooms and storage memberships remain untouched.
"""
from math import dist
from time import time
from fastapi import HTTPException
from sqlalchemy import select
from app.core.config import settings
from app.core import campaign228
from app.models.game import CharacterStatus,HutRoom
from app.domains.world.navigation_030 import RoomNavMesh, DEFAULT_CELLAR_1_NAVMESH as CELLAR
from app.domains.world import floor172, fate201, storage612

ROOM="storage_648"
CELLAR_ROOM="cellar_1"
ENTRY=(390.,832.)
ARCH=(334.,550.)
BENCH=(235.,790.)
COMMON=(425.,800.)
POINTS=((277.,579.),(250.,616.),(216.,656.),(175.,702.),(140.,753.),
        (374.,579.),(389.,618.),(405.,659.),(420.,706.),(424.,757.))
FEET=((237,568),(200,603),(156,643),(110,688),(66,739),
      (412,568),(435,605),(455,645),(480,692),(492,744))
WIDTHS=(52,60,70,80,92)*2
POLYGON=[(228.,545.),(430.,545.),(515.,735.),(520.,910.),(25.,910.),(42.,740.),(112.,650.)]
# Footprints only; nameplates and item illustrations do not create collision.
def box(x1,y1,x2,y2):return [(float(x1),float(y1)),(float(x2),float(y1)),(float(x2),float(y2)),(float(x1),float(y2))]
OBSTACLES=[box(x-w/2-3,y-20,x+w/2+3,y+3) for (x,y),w in zip(FEET,WIDTHS)]+[
    box(149,804,321,851),box(372,820,478,864)]
WAYPOINTS={"wp_stairs":ARCH,"wp_workbench":BENCH,"wp_chest":COMMON,
           **{f"wp_chest{i}":p for i,p in enumerate(POINTS,1)},
           "wp_center":(330.,735.),"wp_lower":(340.,791.),"wp_rear":(334.,650.),
           "wp_fore":(345.,880.),"wp_left":(110.,880.),"wp_right":(493.,880.)}
NAV=RoomNavMesh(ROOM,POLYGON,OBSTACLES,WAYPOINTS,[])
# Native route algorithm sees an audited graph, not client-supplied collisions.
names=list(WAYPOINTS)
NAV.edges=[(a,b) for idx,a in enumerate(names) for b in names[idx+1:]
           if NAV.segment_clear(WAYPOINTS[a],WAYPOINTS[b])]

def runtime_scope():
    env=settings.app_env.lower()
    if env in {"development","test"}:
        return True
    if env!="production":
        return False
    try:
        campaign228.release_requirements(require_bound=True)
        return campaign228.configured() is not None
    except HTTPException:
        return False

def enabled():
    return runtime_scope() and settings.enable_storage_room648

def admitted():
    return enabled() and settings.enable_personal_storage612 and (settings.app_env.lower()!="production" or settings.enable_wisdom266)

def current(char):
    raw=char.narrative or {}
    return raw.get("room",char.room_location)==ROOM or char.room_location==ROOM

def consistent(char,room):
    return floor172.current_room(char)==room and char.room_location==room

def dead(char):
    raw=char.narrative or {};state=raw.get("sparks153")
    return isinstance(state,dict) and state.get("sparks")==0

def near(char,p,nav=NAV):
    raw=char.narrative or {}; pos=raw.get("position")
    return (isinstance(pos,(list,tuple)) and len(pos)==2 and nav.is_point_walkable(tuple(pos)) and dist(pos,p)<=4)

async def room(db,char,code):
    return await db.scalar(select(HutRoom).where(HutRoom.hut_id==char.hut_id,HutRoom.room_code==code))

async def open_cellar(db,char):
    r=await room(db,char,CELLAR_ROOM)
    return bool(r and r.is_unlocked)

async def owner_has_chest(db,char):
    if await storage612.async_mode(db)==storage612.BRIDGE:
        return False
    c=storage612.chests
    return await db.scalar(select(c.c.slot).where(c.c.hut_id==char.hut_id,c.c.owner_char_id==char.id)) is not None

async def free(db,char,*,exit_only=False):
    """Same native travel/adventure reservation constraints as trade, but
    scoped to this room; do not expand trade/other service eligibility."""
    from app.domains.world import coop156, mire063, ridge067, hunt087, grave173, memory175, starosta177, shrine178, leshy179, rune193
    from app.domains.combat import coop_battle157
    from app.api.needs_170 import in_shared_scene
    raw=char.narrative or {}; training=(raw.get("cardBattle389") or {}).get("battle") or {}
    live=await coop156.actor_live(db,char.id) if coop156.stories() else None
    invited=live and live["status"]=="invited" and live["expires_at"]>coop156.clock()
    return (char.onboarding_step>=5 and char.status in ({CharacterStatus.IDLE,CharacterStatus.INFIRMARY} if exit_only else {CharacterStatus.IDLE})
            and (exit_only or (char.hp>0 and not dead(char))) and not raw.get("edge") and not fate201.away(raw)
            and not any(d.away(raw) for d in (mire063,ridge067,hunt087,memory175,starosta177,shrine178,leshy179,rune193))
            and not grave173.any_away(raw) and not raw.get("bed_sleep_until") and raw.get("arrive_at",0)<=time()
            and char.expedition_ends_at is None and (raw.get("_combat061") or {}).get("status")!="active"
            and not (training and not training.get("result")) and not invited and not await coop_battle157.busy(db,char.id)
            and not await in_shared_scene(db,char))

async def repair_mirror(db,char):
    raw=char.narrative or {}
    here=raw.get("room")
    if {here,char.room_location}!={ROOM,CELLAR_ROOM} or not raw.get("resident") or not await free(db,char,exit_only=True):
        return False
    nav=NAV if here==ROOM else CELLAR
    pos=raw.get("position")
    r=await room(db,char,here)
    if not (r and r.is_unlocked and isinstance(pos,(list,tuple)) and len(pos)==2 and nav.is_point_walkable(tuple(pos))):
        return False
    char.room_location=here
    char.pos_x,char.pos_y=pos[0]/540,pos[1]/960
    return True

async def require_station(db,char,point):
    """Only tighten admission inside the new room; old consumers unchanged."""
    if not current(char):
        return
    if not (admitted() and consistent(char,ROOM) and await free(db,char) and near(char,point)
            and await open_cellar(db,char) and (r:=await room(db,char,ROOM)) and r.is_unlocked):
        raise HTTPException(409,"Подойди к действующей станции в личной мастерской")

async def view(db,char,response):
    # No extra queries/runtime content for the rest of the world.
    if not runtime_scope() or not response.get("done"):
        return
    here=response.get("room")
    if here not in {CELLAR_ROOM,ROOM}:
        return
    if not admitted() and here==CELLAR_ROOM:
        if await owner_has_chest(db,char):
            response["storage648"]={"enabled":False,"admissionOpen":False,"legacyDrain":True,
                    "room":ROOM,"entryPoint":list(ENTRY),"exitPoint":list(ARCH)}
        return
    unlocked=await open_cellar(db,char)
    response["storage648"]={"enabled":admitted(),"admissionOpen":admitted(),
        "room":ROOM,"canEnter":admitted() and unlocked and here==CELLAR_ROOM,"canExit":here==ROOM,
        "legacyDrain":False,"entryPoint":list(ENTRY),"exitPoint":list(ARCH),"benchPoint":list(BENCH),"commonPoint":list(COMMON),
        "points":[list(p) for p in POINTS],"width":540,"height":960}

async def navigate(db,char,response,action,requested_goal,revision):
    """Caller holds the native Character lock (and Hut lock on entry). Returns
    the same movement receipt shape as v030, with the actual traversed route."""
    if await storage612.async_mode(db)!=storage612.REVISION:
        raise HTTPException(404,"Личная мастерская ещё недоступна")
    here=response["room"]
    entering=action=="storage648:enter"
    exiting=action=="storage648:exit"
    if not response.get("done") or not consistent(char,here):
        raise HTTPException(409,"Сначала заверши пролог или восстанови своё положение")
    if entering:
        if not admitted() or here!=CELLAR_ROOM or not await open_cellar(db,char) or not await free(db,char):
            raise HTTPException(409,"Вход в личную мастерскую закрыт")
        nav,goal=CELLAR,ENTRY
    else:
        if here!=ROOM or not await free(db,char,exit_only=exiting):
            raise HTTPException(409,"Сначала закончи действующее приключение")
        if exiting:
            nav,goal=NAV,ARCH
        else:
            r=await room(db,char,ROOM)
            if r is None or not r.is_unlocked:
                raise HTTPException(409,"Сначала вернись через арку")
            # Flag OFF still admits a walk to an owned chest/exit to drain
            # existing inventory, but never station operations or entry.
            if action not in {"walk","storage648:bench","storage648:chest"}:
                raise HTTPException(409,"Этого действия нет в личной мастерской")
            if action!="walk" and not admitted():
                raise HTTPException(409,"Рабочая станция закрыта")
            nav,goal=NAV,requested_goal if action=="walk" else BENCH if action=="storage648:bench" else COMMON
    path=goal and nav.find_path(tuple(response["position"]),goal)
    if not path:
        raise HTTPException(409,"Туда не пройти")
    ms=round(sum(dist(a,b) for a,b in zip(path,path[1:]))*3.5)
    target_room=here
    if entering:
        r=await room(db,char,ROOM)
        if r is None:
            db.add(HutRoom(hut_id=char.hut_id,room_code=ROOM,is_unlocked=True,unlock_progress={},stations={}))
            await db.flush()
        elif not r.is_unlocked:
            raise HTTPException(409,"Вход в личную мастерскую закрыт")
        target_room,goal=ROOM,ARCH
        from app.domains.world import wisdom266
        wisdom266.mark_char(char,"storage648")
    elif exiting:
        target_room,goal=CELLAR_ROOM,ENTRY
    char.narrative={**(char.narrative or {}),"resident":True,"room":target_room,"position":goal,
                    "revision":revision+1,"arrive_at":time()+ms/1000}
    char.room_location=target_room
    char.pos_x,char.pos_y=goal[0]/540,goal[1]/960
    return dict(route=path,ms=ms,room=target_room,end=goal,from_room=here)
