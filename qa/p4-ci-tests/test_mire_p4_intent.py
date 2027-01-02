"""Pure P4 adaptation invariants; no production access."""
from copy import deepcopy
import pytest
from app.domains.combat import mire_p4_intent as x

@pytest.fixture
def p():
    return {x.KEY:x.init(),"battle":{"intent":"heavy","enemyMax":85,"result":""},
            "turnStartEnemy":85,"covered":False,"pendingCover":False}

def test_repeated_heavy_only_one_native_surcharge_and_exposure(p):
    old={"loadout":{"initiative":8}}
    x.play(p,old,"club","weapon",{"damage":8})
    x.play(p,old,"club","weapon",{"damage":8})
    assert x.valid(p) and x.incoming(p,old,32)==38
    x.finish(p)
    assert x.incoming(p,old,32)==36
    x.finish(p)
    assert x.incoming(p,old,32)==32

def test_guard_and_wrap_one_coverage_and_no_hidden_stacking(p):
    old={"loadout":{"initiative":8}}
    x.play(p,old,"club","weapon",{"damage":8})
    x.play(p,old,"parry","armor",{"damage":0})
    p["pendingCover"]=True
    assert x.incoming(p,old,32)==38
    x.finish(p)
    assert p["covered"] and not p[x.KEY]["exposed"]
    assert x.incoming(p,old,32)==28
    x.finish(p)
    assert x.incoming(p,old,32)==32

def test_wrap_and_heavy_opposing_native_effects(p):
    old={"loadout":{"initiative":8}}
    p["pendingCover"]=True
    x.play(p,old,"club","weapon",{"damage":8})
    x.finish(p)
    assert p["covered"] and p[x.KEY]["exposed"]
    assert x.incoming(p,old,32)==32

def test_strike_initiative_and_enrage(p):
    old={"loadout":{"initiative":8}}
    p["battle"]["intent"]="strike"
    assert x.incoming(p,old,16)==16
    x.play(p,old,"jab","body",{"damage":3})
    assert x.incoming(p,old,16)==14
    p["turnStartEnemy"]=34
    assert x.incoming(p,old,20)==20
    before=deepcopy(p)
    assert x.incoming(p,old,0)==0 and p==before
    p["battle"]["result"]="win";x.finish(p)
    assert p[x.KEY]==x.init() and not p["covered"] and not p["pendingCover"]
