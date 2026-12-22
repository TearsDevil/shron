"""Equipment truth on new modern encounters, without changing old snapshots."""
from types import SimpleNamespace
from app.domains.combat import gear_062 as gear, sandbox_061 as mire, ridge_067 as ridge, duo157 as duo
from app.domains.world import hunt087

def item(code, category, slot, durability=35, stats=None):
    return SimpleNamespace(id=code,template_code=code,category=category,equipped_slot=slot,
                           quality_score=45,quantity=1,durability=durability,max_durability=35,
                           genetics={"stats":stats or {}})

def weapon(d=35,stats=None):
    return item("knotted_cudgel","WEAPON","MAIN_HAND",d,stats or {"dmg_max":12})

def load(*rows,new=True):
    return gear.build_loadout(rows,gear160=new)

def test_live_weapon_actual_damage_and_broken_unarmed():
    def first(kit):
        state=mire.advance(mire.initial(),"start",kit,"bog_wraith")
        s=mire.advance(state,"attack")
        return state["enemyHp"]-s["enemyHp"],s["condition"]["weapon"]
    empty, intact, broken, worn = [first(k) for k in (load(),load(weapon()),load(weapon(0)),load(weapon(8)))]
    assert 0<empty[0]==broken[0]<worn[0]<intact[0]
    assert broken[1]==0 and empty[1] is None
    assert intact[1]<100
    assert first(load(new=False))[0]>empty[0]

def test_real_armor_and_shield_traits_bounded_by_condition():
    coat=item("hide_coat","ARMOR","BODY",stats={"armor":10})
    belt=item("whetstone_strap","ARMOR","BELT",stats={"armor":999,"stamina_save_pct":100})
    shield=item("bark_buckler","ARMOR","OFF_HAND",stats={"armor":4,"block_chance_pct":20})
    k=load(coat,belt,shield)
    snap=gear.initial_condition(k)
    assert gear.show(k,snap)["defense"]<=10
    assert next(a for a in k["armor"] if a["code"]==belt.template_code)["protection"]==0
    assert gear.stamina_cost(k,snap,10)==8
    assert gear.guard_damage(k,snap,30)<gear.guard_damage(load(),gear.initial_condition(load()),30)
    gear.armor_wear(k,snap,100)
    assert gear.effective(k,snap)[1]==0
    assert gear.guard_damage(k,snap,30)==gear.guard_damage(load(),gear.initial_condition(load()),30)

def test_ridge_story_hunt_gear_snapshot_and_real_wear():
    k=load(weapon(),item("hide_coat","ARMOR","BODY",stats={"armor":5}))
    args=dict(hp=100,stamina=60,route="main",seed=0,weapon_condition=35)
    old=ridge.start("slope_wolf",**args)
    assert "gearKit" not in old
    now=ridge.start("slope_wolf",**args,gear_loadout=k)
    bare=ridge.start("slope_wolf",**(args|{"weapon_condition":0}),gear_loadout=load())
    n=ridge.advance(now,"attack");b=ridge.advance(bare,"attack")
    assert n["enemyHp"]<b["enemyHp"] and n["hp"]>b["hp"]
    assert now["gearCondition"]["weapon"]==100 and n["gearCondition"]["weapon"]<100
    assert n["gearCondition"]["armor"]<100
    h=hunt087.combat_initial("slope_wolf","cautious","contact",hp=100,stamina=50,max_hp=100,max_stamina=60,mire_loadout=k,condition=35)
    assert h["gearKit"]["gearRevision"]==160
    assert ridge.advance(h,"attack")["gearCondition"]["weapon"]<100

def test_duo_uses_actual_durable_equipment_without_phantom_wear():
    k0,k1=load(),load(weapon())
    heroes=[dict(id=str(n),hp=76,maxHp=76,stamina=56,maxStamina=56,attack=11,armor=2,gearKit=k) for n,k in enumerate([k0,k1])]
    s=duo.initial("bog_wraith",heroes,seed=1)
    n=duo.turn(s,["attack","attack"])
    hits={e["actor"]:e["value"] for e in n["events"] if e["type"]=="damage"}
    assert hits[0]<hits[1]
    assert n["heroes"][0]["weaponWear"]==0 and n["heroes"][1]["weaponWear"]>0
    assert n["heroes"][0]["armorWear"]==0
    assert s["heroes"][1]["weaponWear"]==0

def test_warnings_do_not_claim_absent_or_broken_item_is_usable():
    assert {w["code"] for w in gear.warnings([])}=={"weapon_missing","armor_missing","shield_missing"}
    warnings=gear.warnings([weapon(0)])
    assert next(w for w in warnings if w["code"]=="weapon_broken")["action"]=="repair"

def test_ridge_preexisting_snapshot_unchanged_vs_explicit_old_gear():
    args=dict(hp=90,stamina=50,seed=2,weapon_condition=35)
    old=ridge.start("slope_wolf",**args)
    explicit=ridge.start("slope_wolf",**args,gear_loadout=load(weapon(),new=False))
    assert old==explicit
    assert ridge.advance(old,"attack")==ridge.advance(explicit,"attack")
