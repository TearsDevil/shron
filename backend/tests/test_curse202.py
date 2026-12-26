"""Small deterministic tests for real application helpers, not separate balance."""
from copy import deepcopy
from types import SimpleNamespace
import time,uuid
from app.domains.world import curse202 as c,fate200,fate201,survival
from app.domains.combat import ridge_067 as r, appearance_120
from app.models.game import CharacterGender,CharacterStatus,ItemCategory

def hero(*codes):
    ch=SimpleNamespace(id=uuid.uuid4(),gender=CharacterGender.MALE,appearance={"preset":"preset_m_hunter_0"},
        narrative={},hp=50,max_hp=100,stamina=0,max_stamina=100,status=CharacterStatus.IDLE)
    s=dict(step=0,now=int(time.time()),curses={},cooldowns={})
    for code in codes:fate200.inflict(s,code)
    fate201.save_condition_state(ch,s);return ch

def test_time_and_identity():
    ch=hero("mirror_flesh","dead_grip")
    raw=deepcopy(ch.narrative);original=deepcopy(ch.appearance)
    assert c.appearance(ch)["gender"]=="FEMALE"
    assert appearance_120.combat_appearance(ch)=={"model":"female","preset":"preset_f_scout_0"}
    w=SimpleNamespace(category=ItemCategory.WEAPON,equipped_slot="MAIN_HAND")
    assert c.suppress_weapon(ch,[w])==[] and w.equipped_slot=="MAIN_HAND"
    assert c.active_codes(ch,int(time.time())+72*3600)==frozenset()
    assert ch.appearance==original and ch.narrative==raw

def test_sleepless_recovery_no_trap():
    ch=hero("sleepless")
    now=int(time.time());raw={"rest":now-120};survival.rest(ch,raw,now)
    assert ch.stamina==6
    for _ in range(10):now+=20;survival.rest(ch,raw,now)
    assert ch.stamina==16
    assert c.recover(ch,1)==1 and c.recover(ch,20)==10

def test_baseline_and_actual_ridge_turn():
    base=r.start("slope_wolf",hp=80,stamina=40,weapon_condition=40,seed=1)
    orig=deepcopy(base)
    a=r.advance(base,"attack");b=r.advance(base,"attack",curse_codes=())
    assert a==b and base==orig
    v=r.advance(base,"attack",curse_codes={"ash_thirst","rust_breath","cold_blood"})
    assert v["stamina"]==max(0,a["stamina"]-1)
    assert v["weaponCondition"]==a["weaponCondition"]-1
    assert v["hp"]<=a["hp"]
    # No afflicted hero can be trapped in combat solely by these tags.
    assert r.advance(v,"retreat",curse_codes={"dead_grip"})["status"]=="retreated"

def test_no_side_effect_and_baseline():
    h=hero()
    assert c.active_codes(h)==frozenset()
    assert c.recover(h,20)==20 and c.wear(h,4)==4 and c.damage(h,10)==10
    assert c.stamina(h,-3)==-3 and c.awareness(h)==0 and c.craft_penalty(h)==0
    ch=hero("crooked_sight","hunter_shadow","cold_blood","mute","oath_bind")
    assert c.awareness(ch)==.2 and c.craft_penalty(ch)==2
    assert c.effective_stat("intellect",5,c.active_codes(ch))==2
