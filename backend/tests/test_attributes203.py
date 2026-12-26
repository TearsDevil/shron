"""Directed real native resolver and mechanics checks. No forced outcomes in
runtime. Construct only isolated in-memory ORM rows, no network/production.
"""
from copy import deepcopy
from types import SimpleNamespace
import time, uuid
import pytest
from app.core.config import settings
from app.domains.world import attributes203 as a, fate201 as f, fate199 as old, fate200 as rules, adventure164 as adv, survival as s, curse202
from app.domains.crafting import equipment160 as e
from app.models.game import Character, CharacterStatus, CharacterGender, Item, ItemCategory, ItemRarity

NOW=int(time.time())
def hero(stat=None,n=9):
    raw={"resident":True,"onboarding_completed":True}
    h=Character(id=uuid.uuid4(),hut_id=uuid.uuid4(),user_id=uuid.uuid4(),name="QA203",
        gender=CharacterGender.MALE,appearance={"preset":"preset_m_wanderer_0"},
        onboarding_step=5,status=CharacterStatus.IDLE,hp=100,max_hp=100,
        stamina=100,max_stamina=100,narrative=raw,traits={},skills={},unlocked_recipes=[])
    if stat:
        h.skills={f.KEY:{"schema":2,"rules_version":f.VERSION,"xp":old.THRESHOLDS[12],
                         "allocated":{k:n if k==stat else 0 for k in old.STATS},"milestones":[]}}
    h.items=[]
    return h

def item(h, code, cat, slot, stat=None):
    return Item(id=uuid.uuid4(),owner_char_id=h.id,hut_id=h.hut_id,template_code=code,
      equipped_slot=slot,category=cat,quantity=1,durability=50,max_durability=50,
      genetics={"stats":stat or {}},rarity=ItemRarity.COMMON)

def make_run(stage,h,flags=(),trust=0):
    r=rules.init_run({"weather":"clear","part":"day"},f.catalogue(),now=NOW)
    r.update(stage=stage,trust=trust,flags=list(flags),rules_version=f.VERSION)
    return r

def action(h,r,choice,items=()):
    st=rules.scene(f.catalogue(),r["stage"])
    qualified=next(c for c in st["choices"] if c["id"]==choice)
    sid,c,o=f.resolve(h,r,items,adv.action_id(f.catalogue(),st,qualified),1)
    return c,o

@pytest.fixture(autouse=True)
def candidate(monkeypatch):
    monkeypatch.setattr(settings,"enable_fate201",True)
    monkeypatch.setattr(settings,"fate201_secret","shron-203-local-directed-secret-xxxxxxxx")

@pytest.mark.parametrize("stat,event,choice",[
    ("strength","OE_03","c2"),("dexterity","RM_03","c1"),
    ("endurance","RM_06","c2"),("intellect","OE_13","c2"),
    ("will","RM_02","c1"),("charisma","AS_04","c1"),
])
def test_native_actions_actual_weights(stat,event,choice,monkeypatch):
    event="PROP_042_EVT_"+event
    c=next(x for x in s.catalog[event]["choices"] if x["id"]==choice)
    base=hero();special=hero(stat,18)
    edge={"event":event,"phase":"day"}
    old_weights=s.odds(base,edge,c,[],set())
    weights=s.odds(special,edge,c,[],set())
    assert len(weights)>1 and weights[0]>old_weights[0] and weights[1:]==old_weights[1:]
    # Exact profile shape and legacy skills are untouched. All other builds
    # retain the old weights for this concrete action.
    before=deepcopy(special.skills)
    for oth in set(old.STATS)-{stat}:
        assert s.odds(hero(oth,18),edge,c,[],set())==old_weights
    assert special.skills==before
    monkeypatch.setattr(settings,"enable_fate201",False)
    assert s.odds(special,edge,c,[],set())==old_weights

def test_explicit_native_map():
    for key in a.BY_ACTION:
        event,choice=key.split(":");site=s.catalog["PROP_042_EVT_"+event]
        found=next(x for x in site["choices"] if x["id"]==choice)
        assert len(found["possible_outcomes"])>1
    # Recklessly reaching into a bee nest is not improved by brute force.
    assert not a.travel_bonus(hero("strength",18),"PROP_042_EVT_OE_12","c2")

def test_actual_rest_and_curse():
    for h,expected in [(hero(),12),(hero("endurance",12),15),(hero("strength",12),12)]:
        h.stamina=0
        raw={"rest":NOW-120};s.rest(h,raw,NOW)
        assert h.stamina==expected
        s.rest(h,raw,NOW)
        assert h.stamina==expected
    h=hero("endurance",12);h.stamina=0
    run=make_run("P01",h);rules.inflict(run,"sleepless");f.save_condition_state(h,run)
    raw={"rest":NOW-120};s.rest(h,raw,NOW)
    assert h.stamina==7
    s.rest(h,raw,NOW+8)
    assert h.stamina==8
    # High endurance doesn't restore Sparks, health faster or erase affliction.
    assert "sleepless" in curse202.active_codes(h,NOW)

def test_native_quality_and_curse():
    a0=hero();a1=hero("intellect",18)
    rec=SimpleNamespace(craft=SimpleNamespace(profession="smith"))
    assert e._quality(a1,rec)[2:]==tuple(x+3 for x in e._quality(a0,rec)[2:])
    run=make_run("P01",a1);rules.inflict(run,"crooked_sight");f.save_condition_state(a1,run)
    # Actual effective intellect 21→18 implies +2 and the existing -2 quality curse.
    assert e._quality(a1,rec)==e._quality(a0,rec)

def test_prepared_strength_rescue_real_application():
    h=hero("strength",10);w=item(h,"knotted_cudgel",ItemCategory.WEAPON,"MAIN_HAND")
    r=make_run("P02",h);c,o=action(h,r,"CP02_D",[w])
    assert o["id"]=="OP02_D_STRENGTH203"
    rules.apply(h,r,[w],o,choice=c,secret=f.secret())
    assert r["stage"]=="P03" and "aksinya" in r["metrics"]["rescued"]
    assert 0<h.hp<100 and 0<h.stamina<100 and w.durability==44
    assert action(hero("intellect"),make_run("P02",hero()),"CP02_D")[1]["id"]=="OP02_D_BARE"
    # Strong but empty-handed does not magically beat an armed raider.
    assert action(hero("strength",18),make_run("P02",h),"CP02_D")[1]["id"]=="OP02_D_BARE"

def test_dexterity_route_and_heavy_equipment_priority():
    h=hero("dexterity",12);r=make_run("P04",h)
    c,o=action(h,r,"CP04_B")
    assert o["id"]=="OP04_B_BODY203" and o["next_scene"]=="N02"
    armor=item(h,"hide_coat",ItemCategory.ARMOR,"BODY",{"armor":8})
    assert action(h,r,"CP04_B",[armor])[1]["id"]=="OP04_B_HEAVY"
    rules.inflict(r,"hunter_shadow");assert action(h,r,"CP04_B")[1]["id"]=="OP04_B_PLAIN"
    r=make_run("P04",h);h.stamina=10;assert action(h,r,"CP04_B")[1]["id"]=="OP04_B_PLAIN"

def test_will_cannot_replace_preparation():
    h=hero("will",9);r=make_run("N03",h);c,o=action(h,r,"CN03_F")
    assert o["id"]=="ON03_F_WILL203"
    rules.apply(h,r,[],o,choice=c)
    assert not rules.active_curses(r) and h.stamina==93
    h.stamina=10;r=make_run("N03",h)
    assert action(h,r,"CN03_F")[1]["id"]=="ON03_F_SLEEP"

def test_intellect_requires_real_evidence():
    h=hero("intellect",9)
    r=make_run("N03",h,["prisoner_map"])
    c,o=action(h,r,"CN03_G_203");assert o["id"]=="ON03_G_PLAN203"
    rules.apply(h,r,[],o,choice=c)
    assert "riot_ordered" in r["flags"]
    r=make_run("N03",h)
    assert action(h,r,"CN03_G_203")[1]["id"]=="ON03_G_UNCERTAIN203"

@pytest.mark.parametrize("stat,flags",[("strength",["riot_started","fedot_safe"]),("endurance",["prison_gate","gordey_safe"])])
def test_non_social_victory_requires_work_hp_and_stamina(stat,flags):
    h=hero(stat,10);r=make_run("N07",h,flags)
    c,o=action(h,r,"CN07_G_203");assert o["id"]=="ON07_G_KEEP203"
    observed,ending=rules.apply(h,r,[],o,choice=c,secret=f.secret())
    assert ending=="END_RIOT_SAFE" and r["captivity"]=="released"
    assert h.hp==95 and h.stamina==82
    assert set(r["metrics"]["rescued"])=={"fedot","gordey"}
    assert r["metrics"]["found"]=={} # no free equipment or repeat loot.
    assert action(h,make_run("N07",h,flags+["warden_betrayed"]),"CN07_G_203")[1]["id"]=="ON07_G_BETRAY203"
    h.stamina=10
    assert action(h,make_run("N07",h,flags),"CN07_G_203")[1]["id"]=="ON07_G_SLIP203"

def test_voice_and_betrayal_not_overridden_by_charisma():
    h=hero("charisma",21)
    r=make_run("N10",h,["warden_deal"],3)
    assert action(h,r,"CN10_C")[1]["id"]=="ON10_C_AGREE"
    for betrayal in ("warden_betrayed","villagers_betrayed"):
        r["flags"]=["warden_deal",betrayal]
        assert action(h,r,"CN10_C")[1]["id"]=="ON10_C_DENY"
    r=make_run("N07",h,["riot_ordered"]);rules.inflict(r,"mute")
    assert "CN07_C" not in {x["id"] for x in rules.visible_choices(f.catalogue(),r,f.context(h,r,[]))}
    # Martial retreat already earned: no additional voice/charisma requirement.
    r=make_run("N11",h,["radogor_retreat"]);rules.inflict(r,"mute")
    c,o=action(h,r,"CN11_F_203");assert o["ending_id"]=="END_RADOGOR_DRIVEN"
    assert all(set(c)=={"id","label"} for c in f.present(h,r,[])["choices"])
