"""F5 isolated shared payment, exact keys, personal right, navigation and rollback."""
import asyncio
import time
import pytest
from sqlalchemy import select
from app.core.config import settings
from app.models.game import Character,Hut,HutRoom,Item,ItemCategory
from app.domains.world import floor194 as f,floor176,rune193
from .test_floor176 import fixture
from .test_package5_integration import test_client
from .test_floor172 import read,command

@pytest.fixture(autouse=True)
def flags(monkeypatch):
    for name in ("enable_floor172","enable_grave173","enable_floor174","enable_memory175",
                 "enable_floor176","enable_starosta177","enable_shrine178","enable_leshy179",
                 "enable_leshy179_art_ready","enable_rune193","enable_floor194","enable_floor194_charge"):
        monkeypatch.setattr(settings,name,True)
    monkeypatch.setattr(settings,"app_env","development")

def test_nav_and_policy(monkeypatch):
    for nav in f.LOWER,f.NAV:
        assert all(nav.find_path(a,b) for a in nav.waypoints.values() for b in nav.waypoints.values())
    assert not f.NAV.is_point_walkable((397,709))
    assert not f.NAV.is_point_walkable((390,590)) # distant arch
    assert not f.NAV.is_point_walkable((510,700))
    monkeypatch.setattr(settings,"app_env","production")
    assert f.enabled() and f.charge_enabled()
    monkeypatch.setattr(settings,"enable_floor194_charge",False)
    assert f.enabled() and not f.charge_enabled()
    monkeypatch.setattr(settings,"enable_floor194",False)
    assert not f.enabled() and not f.charge_enabled()

async def seed(c,ss,method,old_open=False,old_paid=False,shared=False):
    hid,players=await fixture(c,ss,("keep","share","question",None),paid=True)
    async with ss() as db:
        house=await db.get(Hut,hid)
        house.shared_storage={**house.shared_storage,"rune_key":int(shared)}
        for r in (await db.scalars(select(HutRoom).where(HutRoom.hut_id==hid))).all():
            if r.room_code==f.ROOM:
                r.is_unlocked=old_open
                r.unlock_progress={"rune_key":int(old_paid),"old_marker":7}
                r.stations={"old_marker":1,**({"altar":2} if old_open else {})}
        for (pair,end) in zip(players,("custodian","witness","inquiry",None)):
            if end is None:continue
            ch=await db.get(Character,pair[0])
            p=f.LOWER.waypoints["wp_lower_hatch194"]
            ch.narrative={**ch.narrative,"room":floor176.ROOM,"position":p,"arrive_at":0,
                floor176.KEY:{**{k:True for k in floor176.FLAGS},"decision":"trust"},
                rune193.KEY:{"step":"complete","rewarded":True,"sanctumInquiryRight":True,
                              "ending":end,"futureKeyCredit":{"kind":"personal_verification","quantity":1,"used":False}}}
            ch.room_location=floor176.ROOM
            ch.pos_x,ch.pos_y=p[0]/540,p[1]/960
            db.add(Item(hut_id=hid,owner_char_id=ch.id,template_code="starosta_key",category=ItemCategory.QUEST,quantity=1))
            if method in ("RESOURCE","QUEST"):
                db.add(Item(hut_id=hid,owner_char_id=ch.id,template_code="rune_key",category=ItemCategory(method),quantity=1))
        await db.commit()
    return hid,players

async def walk(c,ss,pair,state,action,**kw):
    r=await command(c,pair[1],state,action,**kw)
    assert r.status_code==200,r.text
    # Native route already validated and persisted. Advance only wall clock of
    # test travel to avoid five minutes of sleeps, not room or inventory.
    async with ss() as db:
        ch=await db.get(Character,pair[0]);ch.narrative={**ch.narrative,"arrive_at":0};await db.commit()
    return await read(c,pair[1])

@pytest.mark.parametrize("method,old_open,old_paid,shared",[
  ("credit",False,False,False),("RESOURCE",False,False,False),("QUEST",False,False,False),
  ("legacy",False,True,False),("legacy",False,True,True),("shared",False,False,True),("credit",True,True,True),
])
@pytest.mark.asyncio
async def test_exact_single_open_and_evacuate(test_client,monkeypatch,method,old_open,old_paid,shared):
    c,ss=test_client
    hid,players=await seed(c,ss,method,old_open,old_paid,shared)
    a,b,d,new=players
    # All live-policy payments validated on local test DB with APP_ENV=production.
    monkeypatch.setattr(settings,"app_env","production")
    sa,sb=await read(c,a[1]),await read(c,b[1])
    assert not (await read(c,new[1]))["sanctum194"]["eligible"]
    assert (await command(c,new[1],await read(c,new[1]),"down5")).status_code==409
    assert sa["sanctum194"]["eligible"] and sb["sanctum194"]["eligible"]
    assert "method" not in sa["sanctum194"]
    if not old_open:
        assert (await command(c,a[1],sa,"floor194:open:credit",floorQuote="0"*32)).status_code==409
        mode=lambda s:next(k["id"] for k in s["sanctum194"]["keys"] if k["category"]==method) if method in ("RESOURCE","QUEST") else method
        if method in ("RESOURCE","QUEST","shared"):
            selected=mode(sa)
            assert (await command(c,a[1],sa,"floor194:open:"+selected,floorQuote=sa["sanctum194"]["quote"])).status_code==409
            wrong="shared" if selected!="shared" else "00000000-0000-0000-0000-000000000001"
            assert (await command(c,a[1],sa,"floor194:open:"+selected,floorQuote=sa["sanctum194"]["quote"],floorDebitConfirm=wrong)).status_code==409
            assert not (await read(c,a[1]))["sanctum194"]["open"]
        if method=="legacy":
            assert sa["sanctum194"]["legacy"] and not sa["sanctum194"]["shared"] and not sa["sanctum194"]["credit"] and not sa["sanctum194"]["keys"]
            monkeypatch.setattr(settings,"enable_floor194_charge",False)
            sa,sb=await read(c,a[1]),await read(c,b[1])
            assert sa["sanctum194"]["canOpen"] and not sa["sanctum194"]["chargeEnabled"]
        responses=await asyncio.gather(*(command(c,p[1],s,"floor194:open:"+mode(s),floorQuote=s["sanctum194"]["quote"],**({"floorDebitConfirm":mode(s)} if method in ("RESOURCE","QUEST","shared") else {})) for p,s in ((a,sa),(b,sb))))
        assert all(r.status_code==200 for r in responses),[r.text for r in responses]
    sa,sb=await read(c,a[1]),await read(c,b[1])
    assert sa["sanctum194"]["open"] and sb["sanctum194"]["open"]
    if settings.enable_decision_memory196:
        observed=[]
        for pair in (a,b):
            page=await c.get("/chronicle158/memory",headers=pair[1],params={"story":"floor194"})
            assert page.status_code==200,page.text
            observed.extend(page.json()["items"])
        assert len(observed)==int(not old_open),observed
        if observed:
            row=observed[0]
            assert row["decision_id"]==("personal_"+method.lower() if method in ("RESOURCE","QUEST") else method)
            assert row["observed"][0]["repeat_count"]==1
    async with ss() as db:
        room=await f.load_room(db,await db.get(Character,a[0]))
        house=await db.get(Hut,hid)
        assert room.is_unlocked and room.unlock_progress["old_marker"]==7
        assert room.stations["old_marker"]==1 and room.stations["altar"]==(2 if old_open else 1)
        assert house.shared_storage["rune_key"]==int(shared and (old_open or method!="shared"))
        keys=(await db.scalars(select(Item).where(Item.hut_id==hid,Item.template_code=="rune_key"))).all()
        assert sum(k.quantity for k in keys)==(2 if method in ("RESOURCE","QUEST") else 0)
        star=(await db.scalars(select(Item).where(Item.hut_id==hid,Item.template_code=="starosta_key"))).all()
        assert sum(k.quantity for k in star)>=3
        used=sum([not f.credit((await db.get(Character,p[0])).narrative) for p in (a,b,d)])
        assert used==int(method=="credit" and not old_open)
    for p,s in ((a,sa),(b,sb)):
        s=await walk(c,ss,p,s,"down5")
        assert s["room"]==f.ROOM
        assert not s["sanctum194"].get("altarText")
        s=await walk(c,ss,p,s,"floor194:altar")
        assert s["sanctum194"]["altarText"]
        if settings.enable_decision_memory196:
            mem=(await c.get("/chronicle158/memory",headers=p[1],params={"story":"floor194"})).json()["items"]
            altar=next(row for row in mem if row["decision_id"]=="altar")
            assert altar["observed"][0]["result"]==f.ALTAR_TEXT
    sa=await read(c,a[1])
    for i in range(10):
        sa=await walk(c,ss,a,sa,"up5")
        assert sa["room"]==floor176.ROOM
        sa=await walk(c,ss,a,sa,"down5")
        assert sa["room"]==f.ROOM
    monkeypatch.setattr(settings,"enable_floor194",False)
    sa=await read(c,a[1])
    assert sa["room"]==floor176.ROOM
    monkeypatch.setattr(settings,"enable_floor176",False)
    sb=await read(c,b[1])
    assert sb["room"]=="smeltery_3"

@pytest.mark.asyncio
async def test_dormant_charge_and_foreign_key(test_client,monkeypatch):
    c,ss=test_client
    _,(a,b,*_)=await seed(c,ss,"QUEST")
    monkeypatch.setattr(settings,"app_env","production")
    sa,sb=await read(c,a[1]),await read(c,b[1])
    key=sb["sanctum194"]["keys"][0]["id"]
    assert (await command(c,a[1],sa,"floor194:open:"+key,floorQuote=sa["sanctum194"]["quote"],floorDebitConfirm=key)).status_code==409
    monkeypatch.setattr(settings,"enable_floor194_charge",False)
    sa=await read(c,a[1])
    assert not sa["sanctum194"]["canOpen"]
    own=sa["sanctum194"]["keys"][0]["id"]
    assert (await command(c,a[1],sa,"floor194:open:"+own,floorQuote=sa["sanctum194"]["quote"],floorDebitConfirm=own)).status_code==409
    assert (await command(c,a[1],sa,"floor194:open:credit",floorQuote=sa["sanctum194"]["quote"])).status_code==409
    assert (await command(c,a[1],sa,"down5")).status_code==409


@pytest.mark.asyncio
async def test_explicit_existing_paid_marker_does_not_take_item_or_credit(test_client,monkeypatch):
    c,ss=test_client
    hid,(a,*_)=await seed(c,ss,"QUEST",shared=True)
    async with ss() as db:
        char=await db.get(Character,a[0])
        room=await f.load_room(db,char)
        room.unlock_progress={**room.unlock_progress,"floor194_paid":True}
        await db.commit()
    monkeypatch.setattr(settings,"app_env","production")
    monkeypatch.setattr(settings,"enable_floor194_charge",False)
    s=await read(c,a[1])
    assert s["sanctum194"]["legacy"] and s["sanctum194"]["canOpen"]
    assert not s["sanctum194"]["shared"] and not s["sanctum194"]["keys"] and not s["sanctum194"]["credit"]
    assert (await command(c,a[1],s,"floor194:open:shared",floorQuote=s["sanctum194"]["quote"],floorDebitConfirm="shared")).status_code==409
    assert (await command(c,a[1],s,"floor194:open:legacy",floorQuote=s["sanctum194"]["quote"])).status_code==200
    async with ss() as db:
        char=await db.get(Character,a[0])
        room=await f.load_room(db,char)
        assert room.is_unlocked and f.credit(char.narrative)
        assert (await db.get(Hut,hid)).shared_storage["rune_key"]==1
        assert len(await f.key_rows(db,char))==1
