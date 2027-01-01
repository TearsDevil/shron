"""Fixed equipment properties, native solo/travel commands and old saves."""
from copy import deepcopy
from types import SimpleNamespace
import pytest
from sqlalchemy import select

from app.core.config import settings
from app.core.game_data import game_data_manager
from app.domains.combat import traits169 as t, gear_062 as g, sandbox_061 as m, ridge_067 as r
from app.domains.crafting import equipment160 as eq
from app.domains.world import adventure164, life153
from app.models.game import Character, Item, ItemCategory, ItemRarity
from .test_package5_integration import test_client
from .test_mire063 import isolated as mire_db
from .test_hunt087 import local as hunt_db
from .test_ridge067_integration import isolated
from . import test_mire063 as mire_http, test_hunt087 as hunt_http, test_adventure164 as adv_http, test_ridge067_integration as ridge_http
from .test_mire060 import make_hero, game_view, ok, command

@pytest.fixture(autouse=True)
def enabled(monkeypatch):
    monkeypatch.setattr(settings, "enable_gear160", True)
    monkeypatch.setattr(settings, "enable_equipment160", True)
    monkeypatch.setattr(settings, "enable_traits169", True)

@pytest.fixture
async def cfg():
    return await game_data_manager.reload("traits169")

def variant(cfg,code,*,broken=False):
    e=eq.rows(cfg)[code]; b=cfg.recipes_riddles.recipes[e.base]
    return SimpleNamespace(id=code,template_code=e.base,category=ItemCategory(b.category),
        equipped_slot=b.equipped_slot,quantity=1,durability=0 if broken else e.durability,
        max_durability=e.durability, quality_score=70, genetics=eq._genetics(e,b),
        rarity=ItemRarity(eq.STORAGE[e.rarity]))

def kit(cfg,*codes,on=True,broken=False):
    rows=[variant(cfg,x,broken=broken) for x in codes]
    return g.build_loadout(rows,gear160=True,preparation166=True,trait169=on)

def start(k,foe="bog_wraith"):
    return m.advance(m.initial(),"start",k,foe,enemy_seed=3)

def snap(k,foe,seed=0):
    return r.start(foe,hp=100,stamina=70,seed=seed,
                   weapon_condition=k.get("weaponMaxDurability"), gear_loadout=k)

@pytest.mark.asyncio
async def test_catalogue_projection_preserves_existing_rows_and_flags(cfg,monkeypatch):
    from app.domains.hut.night230 import BONUSES
    # All prior combat properties are retained; watch-only additions have
    # their own server-post property, never a second implicit battle effect.
    # Later craft variants use ordinary equipment stats, without trait169.
    crafted={"160_last_thaw","160_reed_coat","160_quiet_step","160_second_voice",
             "160_third_rooster","160_gate_knocker"}
    assert set(t.PROPERTIES)|set(BONUSES)|crafted==set(eq.rows(cfg))
    assert len(t.PROPERTIES)==12 and len(BONUSES)==6 and len(eq.rows(cfg))==24
    assert not set(t.PROPERTIES)&set(BONUSES)
    assert not crafted.intersection(set(BONUSES)|set(t.PROPERTIES))
    for code in set(BONUSES)|crafted:
        row=variant(cfg,code)
        assert eq.metadata(row)["id"]==code and t.FLAG not in eq.metadata(row) and t.item_code(row) is None
    for code in t.PROPERTIES:
        row=variant(cfg,code)
        saved=deepcopy(row.genetics)
        info=eq.metadata(row)
        assert info["id"]==code and info[t.FLAG]["name"]==t.PROPERTIES[code]["name"]
        assert row.genetics==saved and t.FLAG not in saved and t.FLAG not in saved[eq.META]
        wrong=deepcopy(row);wrong.template_code="not_the_variant"
        assert t.FLAG not in eq.metadata(wrong) and not t.item_code(wrong)
        assert not t.active(kit(cfg,code,broken=True),g.initial_condition(kit(cfg,code,broken=True)),code)
    monkeypatch.setattr(settings,"enable_traits169",False)
    assert not t.enabled() and not t.fields("160_marsh_crusher")
    row=variant(cfg,"160_marsh_crusher")
    assert t.FLAG not in eq.metadata(row) and t.item_code(row)=="160_marsh_crusher"

@pytest.mark.asyncio
@pytest.mark.parametrize("code,foe,action,signals,delta",[
    ("160_grip_club","bog_wraith","attack",{"intent":"strike","trait169PreviousGuard":1},1),
    ("160_leech_spear","pilot_leech","attack",{},2),
    ("160_marsh_crusher","bog_wraith","heavy",{"enemyHp":40,"intent":"strike"},2),
    ("160_boundary_pike","bog_wraith","attack",{"opening":True,"intent":"strike"},2),
    ("160_watch_cleaver","bog_wraith","attack",{"hp":20,"intent":"strike"},2),
])
async def test_native_mire_damage_once_and_not_on_miss(cfg,code,foe,action,signals,delta):
    control=start(kit(cfg,code,on=False),foe); special=start(kit(cfg,code),foe)
    for state in (control,special):
        state.update(signals)
    a,b=m.advance(control,action),m.advance(special,action)
    assert a["enemyHp"]-b["enemyHp"]==delta and b[t.USED]==[code]
    assert b[t.NOTICE] in b["lastEvent"] and m.view(b)[t.NOTICE]==b[t.NOTICE]
    assert t.USED not in special # original state is immutable
    assert a["condition"]==b["condition"] and a["hp"]==b["hp"]
    # Reconciliation or restart never manufactures a second effect.
    again=deepcopy(special);again[t.USED]=[code]
    assert m.advance(again,action)["enemyHp"]==a["enemyHp"]
    broken=start(kit(cfg,code,broken=True),foe);broken.update(signals)
    assert t.NOTICE not in m.advance(broken,action)

@pytest.mark.asyncio
async def test_native_shield_arms_only_real_guard_and_cannot_loop(cfg):
    codes=("160_grip_club","160_hunter_buckler")
    control=start(kit(cfg,*codes,on=False));special=start(kit(cfg,*codes))
    for state in (control,special): state["intent"]="heavy";state["round"]=2
    a,b=m.advance(control,"guard"),m.advance(special,"guard")
    assert b[t.ARMED] and b[t.USED]==["160_hunter_buckler"] and a["hp"]==b["hp"]
    # Both properties may combine once; only 3 total damage, no recursion.
    aa,bb=m.advance(a,"attack"),m.advance(b,"attack")
    assert aa["enemyHp"]-bb["enemyHp"]==3 and not bb.get(t.ARMED)
    assert set(bb[t.USED])==set(codes)
    bb["intent"]="heavy";bb["round"]=2
    assert not m.advance(bb,"guard").get(t.ARMED)
    stale=deepcopy(b);stale["revision"]+=1
    assert m.advance(stale,"attack")["enemyHp"]==aa["enemyHp"]
    b["condition"]["armorPieces"]["OFF_HAND"]=0
    assert m.advance(b,"attack")["enemyHp"]==aa["enemyHp"]-1
    shield_only=start(kit(cfg,"160_hunter_buckler"))
    shield_only["intent"]="heavy"
    assert not m.advance(shield_only,"guard").get(t.ARMED)

@pytest.mark.asyncio
async def test_native_curse_dodge_wolf_frost(cfg):
    pairs=[
        (m, start(kit(cfg,"160_bark_ward",on=False),"mavka"),
         start(kit(cfg,"160_bark_ward"),"mavka"),"guard","160_bark_ward","stamina",2),
        (m, start(kit(cfg,"160_raven_boots",on=False),"bog_wraith"),
         start(kit(cfg,"160_raven_boots"),"bog_wraith"),"dodge","160_raven_boots","stamina",2),
        (r, snap(kit(cfg,"160_wolf_coat",on=False),"slope_wolf"),
         snap(kit(cfg,"160_wolf_coat"),"slope_wolf"),"attack","160_wolf_coat","hp",2),
        (r, snap(kit(cfg,"160_frost_ward",on=False),"frost_wanderer"),
         snap(kit(cfg,"160_frost_ward"),"frost_wanderer"),"attack","160_frost_ward","stamina",2),
    ]
    for engine,a,b,action,code,field,delta in pairs:
        if engine is m:
            a["intent"]=b["intent"]="heavy";a["stamina"]=b["stamina"]=20
        aa,bb=engine.advance(a,action),engine.advance(b,action)
        assert bb[field]-aa[field]==delta,(code,aa,bb)
        assert bb[t.USED]==[code] and bb[t.NOTICE] in bb["lastEvent"]

@pytest.mark.asyncio
async def test_old_solo_snapshot_and_new_disable_pin(cfg,monkeypatch):
    old=start(kit(cfg,"160_leech_spear",on=False),"pilot_leech")
    current=start(kit(cfg,"160_leech_spear"),"pilot_leech")
    old_result=m.advance(old,"attack")
    monkeypatch.setattr(settings,"enable_traits169",False)
    assert m.advance(old,"attack")==old_result and t.USED not in old_result
    assert m.advance(current,"attack")[t.USED]==["160_leech_spear"]

async def install(sessions,hero,code):
    cfg=game_data_manager.current
    row=variant(cfg,code)
    async with sessions() as db:
        char=await db.get(Character,hero)
        for old in (await db.scalars(select(Item).where(Item.owner_char_id==hero,
                        Item.equipped_slot==row.equipped_slot))).all():
            old.equipped_slot=None
        item=Item(owner_char_id=hero,hut_id=char.hut_id,template_code=row.template_code,
                  category=row.category,quantity=1,equipped_slot=row.equipped_slot,rarity=row.rarity,
                  quality_score=row.quality_score,durability=row.durability,max_durability=row.max_durability,
                  genetics=row.genetics)
        db.add(item);await db.flush();ident=item.id;await db.commit()
    return ident

@pytest.mark.asyncio
async def test_real_mire_trait_pin_guard_and_replay(mire_db,monkeypatch):
    c,ss=mire_db
    hero,h=await mire_http.player(c,ss)
    ident=await install(ss,hero,"160_grip_club")
    v=await mire_http.run(c,h,await mire_http.get(c,h),"investigate")
    monkeypatch.setattr(settings,"enable_traits169",False)
    for move in ("follow","read_tracks","inspect_patrol","approach_bolotnik","fight"):
        v=await mire_http.run(c,h,v,move)
    assert v["combat"]["enemy"]["intent"]["id"]=="brace"
    v=await mire_http.run(c,h,v,"guard")
    v=await mire_http.run(c,h,v,"guard")
    before=v
    assert before["combat"]["enemy"]["intent"]["id"]=="strike"
    v=await mire_http.run(c,h,before,"attack")
    assert t.NOTICE in v["combat"] and v["combat"][t.NOTICE]==t.PROPERTIES["160_grip_club"]["notice"]
    replay=await mire_http.post(c,h,before,"attack")
    assert replay.status_code in (200,409)
    fresh=await mire_http.get(c,h)
    assert fresh["combat"]["enemy"]["hp"]==v["combat"]["enemy"]["hp"]
    async with ss() as db:
        row=await db.get(Item,ident)
        assert row.genetics[eq.KEY]=="160_grip_club" and row.quality_score==70 and not t.FLAG in row.genetics
    await mire_http.run(c,h,v,"retreat")

@pytest.mark.asyncio
async def test_real_mire_travel_wound_preserves_old_save(test_client,monkeypatch):
    c,ss=test_client
    monkeypatch.setattr(settings,"app_env","development")
    results=[]
    for on in (False,True):
        monkeypatch.setattr(settings,"enable_traits169",on)
        hero,h=await make_hero(c,ss,arm=False)
        await install(ss,hero,"160_road_coat")
        v=await ok(c,h,await game_view(c,h),"mire:brief:cautious")
        v=await ok(c,h,v,"depart:mire")
        monkeypatch.setattr(settings,"enable_traits169",not on)
        v=await ok(c,h,v,"mire:approach")
        v=await ok(c,h,v,"mire:force")
        edge=v["edge"];assert edge["mireOutcome"]=="B_PARTIAL" and edge["mire"]=="return"
        assert bool(edge.get(t.NOTICE)) is on
        if on:
            assert edge[t.NOTICE] in edge["decisionResult163"]["text"]
        results.append(edge["hp"])
    assert results[1]-results[0]==2

@pytest.mark.asyncio
async def test_actual_hunt_pins_variant(hunt_db,monkeypatch):
    c,ss=hunt_db
    hero,h=await hunt_http.actor(c,ss)
    await install(ss,hero,"160_leech_spear")
    v=await hunt_http.go(c,h,await hunt_http.get(c,h),"start",enemyId="pilot_leech")
    monkeypatch.setattr(settings,"enable_traits169",False)
    v=await hunt_http.go(c,h,v,"ambush")
    before=v
    v=await hunt_http.go(c,h,v,"attack")
    assert v["combat"][t.NOTICE]==t.PROPERTIES["160_leech_spear"]["notice"]
    replay=await hunt_http.send(c,h,before,"attack")
    assert replay.status_code==200 and not replay.json()["applied"]
    assert (await hunt_http.get(c,h))["combat"]["enemy"]["hp"]==v["combat"]["enemy"]["hp"]

@pytest.mark.asyncio
async def test_actual_adventure_stamina_property(test_client,monkeypatch):
    c,ss=test_client
    monkeypatch.setattr(settings,"app_env","development")
    monkeypatch.setattr(settings,"enable_adventure164",True)
    monkeypatch.setattr(settings,"five_sparks153_enabled",True)
    story=adv_http.get_story("ADV_164_02_NAMING_WELL")
    hero,h=await make_hero(c,ss,roads=8,arm=True)
    await install(ss,hero,"160_firm_lapti")
    await adv_http.seed_trip(ss,hero,story)
    v=await game_view(c,h)
    before=v["edge"]["energy"]
    v=await adv_http.follow(c,h,v,story,adv_http.choices_for(story,"C01_C"),concur_last=True)
    assert before-v["edge"]["energy"]==2
    assert v["edge"][t.NOTICE] in v["edge"]["decisionResult163"]["text"]

@pytest.mark.asyncio
async def test_native_ridge_departure_pins_traits(isolated,monkeypatch):
    from app.domains.world import ridge067
    c,ss=isolated
    hero,h,_=await ridge_http.prepare(c,ss,"restore")
    await install(ss,hero,"160_wolf_coat")
    await install(ss,hero,"160_boundary_pike")
    v=await ridge_http.get(c,h)
    for move in ("talk","read_signal_track","depart"):
        v=await ridge_http.go(c,h,v,move)
    monkeypatch.setattr(settings,"enable_traits169",False)
    for move in ("ridge_low","ridge_low","face"):
        v=await ridge_http.go(c,h,v,move)
    async with ss() as db:
        state=(await db.get(Character,hero)).narrative[ridge067.KEY]
        k=state["battle"]["gearKit"]
        assert k[t.FLAG] is True and k["weapon"][t.FLAG]=="160_boundary_pike"
        assert any(p.get(t.FLAG)=="160_wolf_coat" for p in k["armor"])
    await ridge_http.go(c,h,v,"retreat")

@pytest.mark.asyncio
async def test_actual_story_reward_trait_is_exact_and_once(test_client,monkeypatch):
    c,ss=test_client
    monkeypatch.setattr(settings,"app_env","development")
    monkeypatch.setattr(settings,"enable_adventure164",True)
    monkeypatch.setattr(settings,"five_sparks153_enabled",True)
    story=adv_http.get_story("ADV_164_08_GALLOWS_HOARD")
    target=next(e for e in story["endings"] if e["id"]=="END_164_08_GRAND_JACKPOT")
    path=next(adv_http.possible_paths(story,lambda _,ch: ch.get("ending_id")==target["id"]))
    hero,h=await make_hero(c,ss,roads=8,arm=True)
    await adv_http.seed_trip(ss,hero,story)
    async with ss() as db:
        char=await db.get(Character,hero)
        for code,enemy in (("hunt_trophy_marsh_light","bog_wraith"),("hunt_trophy_mavka_wreath","mavka")):
            db.add(Item(hut_id=char.hut_id,owner_char_id=hero,category=ItemCategory.QUEST,template_code=code,
                        quantity=1,genetics={"huntTrophy":enemy}))
        await db.commit()
    v=await adv_http.follow(c,h,await game_view(c,h),story,path,concur_last=True)
    found=v["edge"]["decisionResult163"]["trait169_loot"]
    assert len(found)==1 and found[0]["variant"]=="160_marsh_crusher" and found[0][t.FLAG]["id"]==found[0]["variant"]
    async with ss() as db:
        rows=(await db.scalars(select(Item).where(Item.owner_char_id==hero,Item.template_code=="marsh_crusher"))).all()
        assert len(rows)==1 and eq.metadata(rows[0])[t.FLAG]==found[0][t.FLAG]
    v=await ok(c,h,v,"home")
    assert not v["edge"]
