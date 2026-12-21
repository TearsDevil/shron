from app.domains.combat import ridge_067


def test_bellringer_receipt_does_not_change_fight():
    b = ridge_067.start(ridge_067.BOSS, hp=100, stamina=100, seed=0, weapon_condition=20)
    old = b.copy()
    visual = {}
    actual = ridge_067.advance(b, "lure", bell_visual=visual)
    assert b == old
    assert actual == ridge_067.advance(b, "lure")
    assert visual == dict(intent="listen", phaseBefore=1, phaseAfter=1, reply=False, opening=True,
                          hit=6, damage=0, healed=0, weaponWear=0)
    assert not (set(visual) - {"opening"}) & set(actual)
    assert "bellTurn" not in ridge_067.view(actual)


def test_confirmed_impact_uses_old_phase_and_real_health():
    b = ridge_067.start(ridge_067.BOSS, hp=100, stamina=100, seed=0, weapon_condition=20)
    b.update(phase=2, enemyHp=48, opening=False)
    visual = {}
    actual = ridge_067.advance(b, "attack", bell_visual=visual)
    assert actual == ridge_067.advance(b, "attack")
    assert actual["enemyHp"] == 42
    assert visual["phaseBefore"] == 2 and visual["phaseAfter"] == 3
    assert visual["intent"] == "bell" and visual["reply"]
    assert visual["hit"] == 6 and visual["damage"] == 23 and visual["weaponWear"] == 1
