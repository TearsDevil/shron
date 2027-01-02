"""Exact P4A live shape and immutable provenance tests; actual PG/process
evidence lives in the independent closed recovery harness."""
from copy import deepcopy
from sqlalchemy.engine import make_url
from app.core.config import settings
from app.domains.combat import mire_card714 as c, mire_release714 as base, mire_release714_accessory as a

URL=make_url("postgresql+asyncpg://p4writer@127.0.0.1:55464/shron_mire063_p4_recovery")


def test_exact_shapes_and_independent_defaults(monkeypatch):
    assert type(settings).model_fields["enable_card714_mire_v4_accessory_live"].default is False
    assert c.VERSION4AL!=c.VERSION4A!=c.VERSION4
    for name,shape in a.SHAPES.items():
        assert a.shape_id(shape)==name
        assert not a.shape_id({**shape,"BOOTS":("bast_lapti","COMMON")})
        assert not a.shape_id({k:v for k,v in shape.items() if k!="BELT"})
    assert not a.shape_id({**a.SHAPES["belt-back-v1"],"BACK":("rawhide_satchel","FINE")})
    assert not a.shape_id({**a.SHAPES["belt-fine-body-neck-torch-v1"],"BODY":("hide_coat","COMMON")})


def accessory_pin(slot,template,category):
    return dict(uuid=slot+"-uuid",template=template,slot=slot,category=category,quality=40,
                rarity="COMMON",durability=10,maxDurability=20,fingerprint="f"*64)


def test_accessory_marker_live_off_drain_not_laboratory(monkeypatch):
    for k,v in dict(app_env="production",secret_key="synthetic-policy-secret-not-prod-714",bot_token="714000:TEST",
                    enable_card714_mire_v4_live=False,enable_card714_mire_v4_accessory_live=False).items():
        monkeypatch.setattr(settings,k,v)
    b={"six439":{"gear663":{"rows":{"weapon":{"uuid":"weapon","template":"knotted_cudgel","rarity":"COMMON","plain":False}},
                            "supplyQuotes":{}}}}
    pin={"version":c.VERSION4AL,"enemy":"bog_wraith","weaponUUID":"weapon","attempt":1,"revision":7,
         "battle":b,"gear":{"weapon":{"uuid":"weapon"}},"magic714":None,"knotGuard714":False,
         "accessories714":{"BELT":accessory_pin("BELT","smith_hammer","TOOL"),"BACK":accessory_pin("BACK","rawhide_satchel","ARMOR")}}
    s={"status":"combat","atHut":False,"episode":"backwater","activeEnemy":"bog_wraith","defeated":[],
       "attempt":1,"revision":7,"battle":{"status":"active","enemyProfile":"bog_wraith","rules":62},c.KEY:pin}
    assert not base.can_resume(URL,s)
    assert a.tag_live(pin);assert base.can_resume(URL,s)
    assert a.marker(pin)["shape"]=="belt-back-v1"
    bad=deepcopy(pin);bad["version"]=c.VERSION4A
    assert not base.can_resume(URL,{**s,c.KEY:bad})
    bad=deepcopy(pin);bad[base.MARKER]={"scope":"live"}
    assert not base.can_resume(URL,{**s,c.KEY:bad})
    bad=deepcopy(pin);bad[a.MARKER]["shape"]="belt-fine-body-neck-torch-v1"
    assert not base.can_resume(URL,{**s,c.KEY:bad})
    assert not base.can_resume(URL,{**s,"revision":8})
    monkeypatch.setattr(settings,"app_env","development")
    assert not base.can_resume(URL,s)
    lab=deepcopy(pin);lab.pop(a.MARKER);lab["version"]=c.VERSION4A
    assert base.can_resume(URL,{**s,c.KEY:lab})
