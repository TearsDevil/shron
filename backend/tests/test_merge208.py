"""Compound regressions spanning 203-R2 + 207, not replacement formulas."""
import time
from app.domains.world import expedition, survival, fate201, fate200, curse202
from app.models.game import ItemCategory
from .test_attributes203 import hero, make_run, candidate
from .test_wear207 import kit, values

def test_actual_usage_with_curses():
    ch=hero()
    run=make_run("P01",ch)
    fate200.inflict(run,"rust_breath")
    fate200.inflict(run,"dead_grip")
    fate201.save_condition_state(ch,run)
    assert curse202.no_weapon(ch)
    gear=kit()
    expedition.wear(gear,char=ch)
    assert values(gear)==[35]*6
    expedition.wear(gear,char=ch,weapon=True,armor=True,movement=True)
    assert values(gear)==[35,33,33,35,35,35]
    expedition.wear_outcome(gear,{"id":"EVT_045_DV_01"},{"id":"c2"},{"injury":"minor","gear_wear":3},char=ch)
    assert values(gear)==[35,28,33,35,35,35]
    assert gear[0].equipped_slot=="MAIN_HAND" and gear[0].category==ItemCategory.WEAPON

def test_endurance_sleepless_monotonic_anchor():
    ch=hero("endurance",12)
    ch.stamina=0
    ch.hp=10
    run=make_run("P01",ch)
    fate200.inflict(run,"sleepless")
    fate201.save_condition_state(ch,run)
    now=int(time.time())
    raw={"rest":now-120}
    survival.rest(ch,raw,now)
    assert (ch.hp,ch.stamina)==(14,7)
    survival.rest(ch,raw,now-30,extra=50)
    assert (ch.hp,ch.stamina,raw["rest"])==(14,7,now)
    survival.rest(ch,raw,now)
    assert (ch.hp,ch.stamina)==(14,7)
    survival.rest(ch,raw,now+8)
    assert (ch.hp,ch.stamina,raw["rest"])==(14,8,now+8)
