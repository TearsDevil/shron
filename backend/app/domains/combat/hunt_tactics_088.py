"""Small, hunt-only profile rules. No hidden HP or reward adjustments."""
KEY = "huntTactics"
# Intent to (counter action, clue). A correct defense exposes one next attack.
PROFILES = {
    "bog_wraith": ("heavy", "dodge", "Уклонись от палицы: после промаха откроется бок."),
    "mavka": ("heavy", "guard", "Прикройся от морока; следующий удар найдёт брешь."),
    "pilot_leech": ("heavy", "guard", "Прикройся от ядовитого броска и ударь в открытое брюхо."),
    "pilot_marsh_hunter": ("brace", "guard", "Не атакуй стойку. Выжди под защитой и ответь, когда он раскроется."),
    "slope_wolf": ("pounce", "dodge", "Уйди с линии прыжка, затем ударь сбоку."),
    "bell_raven": ("screech", "cover", "Укройся от крика, пока ворон не успел набрать высоту."),
    "boundary_guard": ("brace", "flank", "Обойди щит. Колющий удар меньше теряет в защите."),
    "frost_wanderer": ("freeze", "cover", "Камень укроет от инея; ударь вслед за порывом."),
    "lost_watchman": ("feint", "flank", "Обойди ложный замах. Усиленный удар в финт оставит тебя открытым."),
}


def live(state, foe):
    return state.get(KEY) == 1 and foe in PROFILES


def hint(foe, intent, opening):
    if opening:
        return "Брешь открыта: используй следующий удар."
    special, _, text = PROFILES[foe]
    if intent == special:
        return text
    if intent in {"brace", "rest"}:
        return "Безопасный миг. Восстанови силы или используй подходящий удар."
    return "На прямой линии противник прикрыт. Береги силы для объявленного манёвра."


def rule(foe, intent, action, opening, damage, damage_type):
    """Return adjusted damage, next opening, and recoil caused by a bad trade."""
    special, counter, _ = PROFILES[foe]
    exposes = intent == special and action == counter
    if action not in {"attack", "heavy"}:
        return damage, exposes, 0
    if opening:
        return damage + 5, False, 0
    if intent == "rest" or (intent == "brace" and foe in {"bog_wraith", "mavka", "pilot_leech"}):
        return damage, False, 0
    if foe == "boundary_guard" and damage_type == "pierce":
        damage = damage * 2 // 3
    elif foe == "pilot_marsh_hunter" and intent == "brace":
        damage = 0
    elif foe == "pilot_marsh_hunter" and intent == "strike":
        damage = damage * 2 // 3
    elif foe == "slope_wolf" and intent == "circle":
        damage //= 2
    else:
        damage //= 3
    bad_trade = 4 if intent == special and (action == "heavy" or foe == "pilot_marsh_hunter") else 0
    return damage, False, bad_trade
