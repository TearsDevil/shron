"""Directed native Scribe core checks, disposable database only."""
import asyncio
from copy import deepcopy
from types import SimpleNamespace as NS
import uuid
import pytest
from sqlalchemy import select
from app.core.config import settings
from app.core.game_data import game_data_manager
from app.models.game import Character, CharacterGender, Item,ItemCategory,ItemRarity
from app.domains.world import scribe213 as s, fate201, fate200, felix212, life153, sparks153, custody201
from app.domains.combat import ridge_067 as native, fate201_magic as magic
from .test_package5_integration import test_client
from .test_mire060 import make_hero


@pytest.fixture(scope="module",autouse=True)
def data():
    asyncio.run(game_data_manager.reload("scribe213"))


@pytest.fixture(autouse=True)
def config(monkeypatch):
    for k,v in dict(enable_fate201=True,enable_fate212=True,enable_fate213=True,
        five_sparks153_enabled=True,enable_fate213_relic=False,
        fate201_secret="local-213-native-secret-strong-private").items():monkeypatch.setattr(settings,k,v)


def hero():
    return NS(id=uuid.UUID(int=42),hut_id=uuid.uuid4(),hp=100,max_hp=100,
              stamina=100,max_stamina=100,narrative={},skills={},traits={},appearance={},
              gender=CharacterGender.MALE,biography_log=[])


def row(char,code="knotted_cudgel",category=ItemCategory.WEAPON,slot="MAIN_HAND"):
    return NS(id=uuid.uuid4(),owner_char_id=char.id,hut_id=char.hut_id,
        template_code=code,category=category,quantity=1,equipped_slot=slot,
        durability=100,max_durability=100,quality_score=75,genetics={"stats":{"dmg_min":14,"dmg_max":20}},rarity="COMMON")


def run():
    return dict(story=fate201.FELIX_MAP,id="scribe-test",stage=s.STAGE,custody={},flags=[],step=5)


def test_native_three_phases_gear_history_and_nonspoiling_projection():
    c=hero();w=row(c);r=run()
    r["flags"]=["clue_deed","clue_order","clue_dates","felix_debt"] # old paid flag must not change pattern
    b=s.begin(c,r,[w],revision=7)
    assert b["scribeFacts"]=={"proof":True,"debt":False,"betrayed":False}
    assert native._intent({**b,"phase":3,"phaseTurn":2,"seed":0})=="rest"
    no_proof={**b,"scribeFacts":{**b["scribeFacts"],"proof":False}}
    assert native._intent({**no_proof,"phase":3,"phaseTurn":2,"seed":0})=="scribe_seal"
    felix212.apply_flags(c,["felix_debt:road:X"])
    debt=s.begin(c,r,[w],revision=8)
    assert native._intent({**debt,"phase":2,"phaseTurn":0,"seed":0})=="scribe_due"
    felix212.apply_flags(c,["felix_debt_paid:road:Y"])
    assert not s._facts(c,r)["debt"]
    phases={1};actions=[];wear=b["weaponCondition"]
    for _ in range(48):
        i=native._intent(b)
        a="heavy" if b["opening"] or i=="rest" else native._INTENTS[i][-1] or "guard"
        if not native._enabled(b,a):a="guard"
        b=native.advance(b,a)
        actions.append(a);phases.add(b["phase"])
        if b["status"]!="active":break
    assert b["status"]=="victory",(b,actions)
    assert phases=={1,2,3} and b["revision"]>3 and b["weaponCondition"]<wear
    r[s.KEY]=b;out=s.view(c,b,[w],r)
    assert "tip" not in out["enemy"]["intent"] and "scribeFacts" not in out
    assert not any(a["id"]=="felix_call" for a in out["actions"])


def test_phase_clamp_receipt_reports_actual_damage_only():
    c=hero();w=row(c);r=run()
    b=s.begin(c,r,[w],revision=7)
    for hp,phase,boundary in ((95,1,88),(57,2,44)):
        visual={}
        prepared={**b,"enemyHp":hp,"phase":phase,"opening":True,"seed":0}
        after=native.advance(prepared,"heavy",bell_visual=visual)
        assert after["enemyHp"]==boundary and after["phase"]==phase+1
        assert visual["hit"]==hp-boundary
        assert f"Противнику −{hp-boundary}" in after["lastEvent"]


def test_unarmed_and_blocked_heavy_does_not_create_damage():
    c=hero();w=row(c);r=run();r["custody"]={str(w.id):{"state":"left","holder":"felix_map"}}
    b=s.begin(c,r,[w],revision=1)
    assert not b["gearCondition"]["weapon"] and not b.get("weaponItemId")
    b["seed"]=0
    n=native.advance(b,"heavy",incantation_effect="force")
    assert n["enemyHp"]==b["enemyHp"] and n["hp"]<b["hp"] and w.durability==100
    with pytest.raises(ValueError):native.advance(b,"heavy",intent_override="rest")
    with pytest.raises(ValueError):native.advance(native.start(native.KEEPER,hp=100,stamina=100),"guard",intent_override="rest")
    corrected=native.advance(b,"guard",intent_override="rest")
    assert corrected["hp"]==b["hp"] and corrected["enemyHp"]==b["enemyHp"] and corrected["revision"]==1


@pytest.mark.asyncio
@pytest.mark.parametrize("kind,flags,phase,hp",[
    ("help",["felix_trusted:A"],1,100),
    ("flee",[],1,100),
    ("betrayal",["felix_betrayed:A"],1,100),
    ("sacrifice",["felix_saved:A","felix_trusted:B"],3,25),
])
async def test_real_call_turn_kind_death_and_no_retry(kind,flags,phase,hp):
    c=hero();c.hp=hp;r=run();felix212.apply_flags(c,flags)
    b=s.begin(c,r,[],revision=2)
    b.update(phase=phase,enemyHp=44 if phase==3 else 132,seed=0);r[s.KEY]=b
    assert s.view(c,b,[],r)["actions"][-1]["id"]=="felix_call"
    n=await s.advance(None,c,r,[],b,"felix_call",revision=3)
    assert n["revision"]==1 and n["enemyHp"]==b["enemyHp"] and n["felixOutcome"]==kind
    assert n["felixReceipt"]["kind"]==kind
    if kind=="sacrifice":
        assert n["hp"]==hp and felix212.read(c.narrative)["dead"] and "felix_dead" in r["flags"]
    else:assert not felix212.read(c.narrative)["dead"]
    if kind=="help":assert n["opening"] and n["hp"]>=b["hp"]-2
    if kind=="betrayal":assert n["hp"]<b["hp"]
    r[s.KEY]=n
    assert not any(x["id"]=="felix_call" for x in s.view(c,n,[],r)["actions"])
    with pytest.raises(ValueError):await s.advance(None,c,r,[],n,"felix_call",revision=4)
    if kind=="sacrifice":
        fresh=run();b=s.begin(c,fresh,[],revision=6)
        assert not any(x["id"]=="felix_call" for x in s.view(c,b,[],fresh)["actions"])


@pytest.mark.asyncio
@pytest.mark.parametrize("sparks",[1,5])
async def test_actual_native_boss_death_last_spark(monkeypatch,sparks):
    from app.domains.world import chronicle158,legacy155
    c=hero();c.hp=2;c.narrative={sparks153.KEY:{"sparks":sparks}}
    async def no_write(*args,**kwargs):pass
    monkeypatch.setattr(chronicle158,"record",no_write)
    monkeypatch.setattr(legacy155,"publish_death",no_write)
    r=run();w=row(c);b=s.begin(c,r,[w],revision=6);b["seed"]=0;r[s.KEY]=b
    n=await s.advance(None,c,r,[w],b,"attack",revision=7)
    assert n["status"]=="defeat" and n["deathReceipt"]["lost_spark"]
    assert c.narrative[sparks153.KEY]["sparks"]==sparks-1
    assert c.hp==1 and r["metrics"]["sparks_spent"]==1 and w.durability<100
    r[s.KEY]=n
    with pytest.raises(ValueError):await s.advance(None,c,r,[w],n,"attack",revision=8)


@pytest.mark.asyncio
async def test_native_exact_left_weapon_custody_release_and_one_semantic_award(test_client):
    client,sessions=test_client
    cid,_=await make_hero(client,sessions,roads=8)
    async with sessions() as db:
        c=await db.get(Character,cid)
        # Exact items seeded for a directed custody scenario; actual capture,
        # release, wear, XP and SQL validation are the native methods.
        r=run()
        felix212.apply_flags(c,["felix_saved:road:fixture"])
        def add(code):
            w=Item(id=uuid.uuid4(),owner_char_id=c.id,hut_id=c.hut_id,template_code=code,
                category=ItemCategory.WEAPON,rarity=ItemRarity.COMMON,quantity=1,
                equipped_slot="MAIN_HAND",durability=90,max_durability=100,quality_score=75,
                genetics={"stats":{"dmg_min":14,"dmg_max":20}})
            db.add(w);return w
        lost=add("hunter_spear");left=add("knotted_cudgel")
        old=add("spiked_club");lost.equipped_slot=None;old.equipped_slot=None
        await db.flush()
        fate200.capture_items(c,r,[lost,left,old])
        fate200.lose_items(c,r,[lost],limit=1)
        fate200.leave_items(r)
        # Distinguish item held/left by other tale; ledger stores exact holder.
        r["custody"][str(old.id)]["holder"]="stockade"
        await custody201.sync_custody(db,c,[lost,left,old],r["custody"])
        await db.commit()
        wanted,leftgen=left.id,deepcopy(left.genetics)
        lostid,oldid=lost.id,old.id
    async with sessions() as db:
        c=await db.get(Character,cid,with_for_update=True)
        items=await custody201.owned_items_for_custody(db,c)
        r["custody"]=await custody201.load_custody(db,c)
        b=s.begin(c,r,items,revision=2);b["seed"]=0;r[s.KEY]=b
        assert not b.get("weaponItemId")
        n=await s.advance(db,c,r,items,b,"felix_call",revision=3)
        assert n["felixOutcome"]=="recovery" and n["returnedItemId"]==str(wanted)
        assert n["weaponItemId"]==str(wanted) and n["weaponCondition"]==90
        assert n["enemyHp"]==132 and n["opening"]
        r[s.KEY]=n
        public=await db.scalar(select(Item).where(Item.id==wanted))
        assert public and public.genetics==leftgen and public.equipped_slot=="MAIN_HAND"
        assert await db.scalar(select(Item).where(Item.id==lostid)) is None
        assert await db.scalar(select(Item).where(Item.id==oldid)) is None
        ledger=await custody201.load_custody(db,c)
        assert ledger[str(wanted)]["state"]=="returned" and ledger[str(lostid)]["state"]=="lost"
        # Play actual native battle until victory, not a seeded terminal result.
        phases={1}
        for rev in range(4,52):
            intent=native._intent(n)
            a="heavy" if n["opening"] or intent=="rest" else native._INTENTS[intent][-1] or "guard"
            if not native._enabled(n,a):a="guard"
            n=await s.advance(db,c,r,items,n,a,revision=rev);r[s.KEY]=n;phases.add(n["phase"])
            if n["status"]!="active":break
        assert n["status"]=="victory" and phases=={1,2,3},n
        assert n["xp"]>0
        from app.domains.world import xp203
        assert await xp203.award(db,c,"boss",native.SCRIBE)==0
        assert public.durability<90
        await db.commit()

@pytest.mark.asyncio
async def test_felix_observation_earned_only_after_real_call():
    c=hero();r=run()
    felix212.apply_flags(c,["felix_trusted:actual"])
    r["flags"]=["clue_deed","clue_order","clue_dates"]
    b=s.begin(c,r,[],revision=2);r[s.KEY]=b
    assert b["scribeFacts"]["proof"]
    visible=s.view(c,b,[],r)
    assert "перо замирает" not in str(visible).lower()
    n=await s.advance(None,c,r,[],b,"felix_call",revision=3)
    assert n["felixOutcome"]=="help" and "перо замирает" in n["felixReceipt"]["message"]
    assert n["enemyHp"]==b["enemyHp"] and n["revision"]==1

def test_scribe_not_added_to_ordinary_hunt():
    from app.domains.world import hunt087
    from app.domains.narrative import bestiary084
    assert native.SCRIBE not in hunt087.REGIONS
    assert native.SCRIBE not in bestiary084._ridge
    assert len(hunt087.REGIONS)==9


def test_boss_visible_tells218_no_hidden_counter_or_get_mutation():
    """Both bosses project only present movement, preserving native pattern
    and keeping the private counter/next-turn advice out of the public tell."""
    from app.domains.world import keeper209 as keeper
    c=hero();w=row(c);r=run()
    variants=[
      (s,s.begin(c,r,[w],revision=7),native._SCRIBE_PHASES,{}),
      (s,s.begin(c,r,[w],revision=7),native._SCRIBE_PHASES,{"debt":True,"betrayed":True}),
      (keeper,keeper.begin(c,{},[w],revision=7),native._KEEPER_PHASES,{})
    ]
    encountered=set()
    for module,base,pat,facts in variants:
      for phase,(_,moves) in enumerate(pat,1):
       for turn in range(len(moves)):
        b={**base,"phase":phase,"phaseTurn":turn,"seed":0}
        if module is s:b["scribeFacts"]={**b.get("scribeFacts",{}),**facts}
        old=deepcopy(b)
        visible=module.view(c,b,[w],r if module is s else {})
        i=visible["enemy"]["intent"]
        assert b==old
        assert i["id"]==native._intent(b)
        assert set(i)=={"id","label","tell"},i
        assert i["tell"] and not any(x in i["tell"].lower() for x in ("лучше","используй","вероятность","успех","правильный","безопасное окно"))
        assert "tip" not in i and "counter" not in i
        encountered.add((module.__name__,i["id"]))
    assert (s.__name__,"scribe_due") in encountered
    assert (s.__name__,"feint") in encountered
    assert (keeper.__name__,"keeper_due") in encountered
    assert (keeper.__name__,"rest") in encountered
