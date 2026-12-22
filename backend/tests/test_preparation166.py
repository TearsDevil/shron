"""Only new solo boss snapshots use 166: normal foes, training and old saves keep 160."""
from copy import deepcopy
from app.domains.combat import gear_062 as gear, sandbox_061 as mire, ridge_067 as ridge, gatekeeper_063 as boss
from tests.test_gear160 import item, weapon


def kit(*rows, new=True):
    return gear.build_loadout(rows, gear160=True, preparation166=new)


def mire_start(loadout, enemy=boss.ID, seed=3):
    return mire.advance(mire.initial(), 'start',loadout,enemy,enemy_seed=seed)


def ridge_start(loadout, enemy=ridge.BOSS):
    return ridge.start(enemy,hp=100,stamina=100,route='shelter',seed=0,weapon_condition=35,gear_loadout=loadout)


def test_marker_only_new_versioned_equipment():
    assert kit(weapon()).get('preparation166') is True
    assert 'preparation166' not in kit(weapon(),new=False)
    assert 'preparation166' not in gear.build_loadout([weapon()],preparation166=True)


def test_old_and_normal_encounters_unchanged():
    for engine, start, foe in ((mire,mire_start,'bog_wraith'),(ridge,ridge_start,'slope_wolf')):
        old=start(kit(weapon(),new=False),foe)
        new=start(kit(weapon()),foe)
        assert engine.view(old)==engine.view(new)
        a,b=engine.advance(old,'attack'),engine.advance(new,'attack')
        b[('loadout' if engine is mire else 'gearKit')].pop('preparation166')
        assert a==b
    old=mire_start(kit(weapon(),new=False))
    again=mire.advance(deepcopy(old),'attack')
    assert again==mire.advance(old,'attack') and 'preparation166' not in old['loadout']


def test_shield_only_deliberate_guard_protection_and_true_public_defense():
    shield=item('bark_buckler','ARMOR','OFF_HAND',stats={'armor':5})
    no=kit(weapon()); yes=kit(weapon(),shield)
    n,y=gear.initial_condition(no),gear.initial_condition(yes)
    assert gear.boss_body_armor166(no,n)==gear.boss_body_armor166(yes,y)==0
    assert gear.guard_damage(yes,y,30)<gear.guard_damage(no,n,30)
    assert mire.view(mire_start(yes))['loadout']['defense']==0
    assert ridge.view(ridge_start(yes))['loadout']['defense']==0
    assert gear.show(yes,y)['defense']>0  # normal encounter display is unchanged


def test_announced_gatekeeper_heavy_can_be_evaded_not_spammed():
    s=mire_start(kit(weapon())); s['intent']='heavy'
    hit=mire.advance(s,'attack'); dodge=mire.advance(s,'dodge')
    assert hit['enemyHp']==s['enemyHp'] and hit['hp']<s['hp']
    assert dodge['hp']==s['hp'] and dodge['enemyHp']==s['enemyHp']
    assert mire.advance(s,'retreat')['status']=='retreated'
    assert s['hp']==s['loadout']['hp'] and s['status']=='active'


def test_bell_lure_is_an_opening_not_phantom_damage():
    s=ridge_start(kit(weapon()))
    assert ridge.view(s)['enemy']['intent']['id']=='listen'
    n=ridge.advance(s,'lure')
    assert n['enemyHp']==s['enemyHp'] and n['opening'] and n['hp']==s['hp']
    h=ridge.advance(n,'attack')
    assert h['enemyHp']<n['enemyHp'] and h['hp']<n['hp']
    assert ridge.advance(n,'retreat')['status']=='retreated'


def test_boss_weapon_wear_depends_on_actual_durability():
    normal=weapon(); strong=weapon(); strong.max_durability=70; strong.durability=70
    a,b=[mire_start(kit(i)) for i in (normal,strong)]
    a['intent']=b['intent']='strike'
    aa,bb=mire.advance(a,'attack'),mire.advance(b,'attack')
    assert aa['enemyHp']==bb['enemyHp']
    assert aa['condition']['weapon']<bb['condition']['weapon']<100


def test_boss_preparation_advice_points_to_existing_recipe():
    weak=weapon(stats={'dmg_max':9});weak.quality_score=30
    coat=item('hide_coat','ARMOR','BODY',stats={'armor':5})
    shield=item('bark_buckler','ARMOR','OFF_HAND',stats={'armor':5})
    rows=[weak,coat,shield]
    assert gear.warnings(rows)==[]
    advice=gear.warnings(rows,boss166=True,equipment160=True)
    assert {w['recipeCode'] for w in advice}=={'160_grip_club','field_wrap'}
