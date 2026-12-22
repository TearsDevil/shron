"""Fixed authored properties: no new rarity, stats, RNG or implicit inventory mutation.

Only native solo kits and fresh journeys opt in. A single property fires once
per encounter (or per expedition for road properties); its state lives in
the existing committed battle/edge. Gear has to remain serviceable.
"""
from app.core.config import settings

FLAG = "trait169"
USED = "trait169Used"
NOTICE = "trait169_notice"
ARMED = "trait169Armed"

# ID is the existing equipment160 variant, not the canonical base template.
# All properties are positive additions to old items; costly actions already
# have a real price in the underlying game. No retrofit of negative modifiers.
def entry(name, description, effect, condition, limit, drawback, notice):
    return dict(name=name, description=description, effect=effect, condition=condition,
                limit=limit, drawback=drawback, notice=notice)

PROPERTIES = {
    "160_grip_club": entry("Верный хват","Обмотка не отпускает ладонь.","+1 урона","Первый быстрый удар сразу после защиты, если попал.","Один раз за сольный бой.","Не усиливает тяжёлые удары.","Плотная обмотка удержала удар."),
    "160_hunter_buckler": entry("Костяной зацеп","Крюк ловит вражеское оружие.","+2 урона следующему попавшему удару","Защита от реальной атаки исправным щитом (не менее 35% прочности); оружие и щит ещё исправны в следующий ход.","Один раз за сольный бой; окно исчезает через ход.","Нужны защита и отдельный атакующий ход. Промах теряет окно.","Щит поймал удар. Открылась возможность для контратаки."),
    "160_bark_ward": entry("Угли очага","Дым родного очага рассеивает морок.","На 2 единицы меньше потери сил от морока Мавки; на дороге или в истории на 1 шаг меньше нового проклятия.","Надет исправный знак; реальный всплеск морока или новое проклятие.","Один раз за бой или вылазку.","Не снимает уже действующее проклятие и не заменяет противоядие.","Береста зашептала: морок ослаб."),
    "160_leech_spear": entry("Держать дистанцию","Острие встречает пиявочника издалека.","+2 урона","Первый попавший быстрый удар по Пиявочнику вне его защитной стойки.","Один раз за сольный бой с Пиявочником.","Против иных врагов не действует.","Длинное острие не подпустило Пиявочника."),
    "160_wolf_coat": entry("Мех против клыков","Волчья шкура принимает клыки сородича.","До 2 меньше полученного урона (удар сохраняет не менее 1).","Первый попавший прыжок Крутового волка, после обычной защиты.","Один раз за сольный бой.","Не действует против иных врагов или уклонённых ударов.","Волчий мех задержал клыки."),
    "160_raven_boots": entry("Тихий отскок","Мягкая подкладка не мешает резкому шагу.","До +2 сил","Первое успешное уклонение, когда есть место для восстановления сил.","Один раз за сольный бой.","Нужен успешный уход от удара; не работает при полной шкале.","Сапоги помогли мягко отскочить."),
    "160_marsh_crusher": entry("Тлеющий разлом","Болотный огонёк находит трещину в защите.","+2 урона","Первый успешный тяжёлый удар по врагу с половиной здоровья или меньше вне защитной стойки.","Один раз за сольный бой.","Тяжёлый удар по-прежнему требует больше сил и прочности; замах может быть сорван.","Тлеющая гать расколола ослабевшую защиту."),
    "160_boundary_pike": entry("Укол в брешь","Упругое древко помогает подхватить открытый угол.","+2 урона","Первый попавший удар в уже открытую брешь вне стойки врага.","Один раз за сольный бой.","Брешь нужно открыть штатной тактикой.","Рогатина нашла открытый бок."),
    "160_watch_cleaver": entry("Последний рубеж","Имена дозорных напоминают о последнем рубеже.","+2 урона","Первый попавший быстрый удар при здоровье героя не выше четверти.","Один раз за сольный бой.","Рискованное состояние; не лечит и не воскрешает.","Имена дозорных блеснули на последнем рубеже."),
    "160_frost_ward": entry("Тёплый янтарь","Внутри янтаря ещё дышит оттепель.","До 2 меньше потери сил","Первый ледяной порыв Инеевого странника, от которого герой не укрылся.","Один раз за сольный бой.","Не отменяет урон порыва; не работает в другой схватке.","Янтарная искра приглушила ледяной порыв."),
    "160_road_coat": entry("Швы внахлёст","Плотные швы удерживают кожу, когда тропа цепляется.","До 2 меньше потери здоровья, рана остаётся.","Первое фактическое ранение от решения или события в вылазке, если поддоспешник исправен.","Один раз за вылазку.","Не отменяет явно смертельный исход или потерю предметов.","Поддоспешник принял часть раны на швы."),
    "160_firm_lapti": entry("Двойное плетение","Плотное лыко держит стопу на кочках.","До 1 меньше дополнительных потерь сил","Первый результат путешествия с отрицательной потерей сил (не стоимость выбора).","Один раз за вылазку.","Не заменяет обычную экономию сил при движении.","Двойное плетение удержало тебя на тропе."),
}

def enabled():
    return bool(settings.enable_traits169 and settings.enable_equipment160 and settings.enable_gear160)

def dto(code):
    if not enabled() or code not in PROPERTIES:
        return None
    data = PROPERTIES[code]
    return {"id":code, **{k:v for k,v in data.items() if k != "notice"}}

def fields(code):
    data = dto(code)
    return {FLAG:data} if data else {}

def item_code(item):
    # Match the actual canonical variant; do not attach properties to old
    # ordinary base gear or arbitrary genetics/stat values.
    from app.domains.crafting import equipment160
    from app.core.game_data import game_data_manager
    meta = equipment160.metadata(item)
    code = meta and meta.get("id")
    row = equipment160.rows(game_data_manager.current).get(code)
    return code if row and row.base == item.template_code and code in PROPERTIES else None

def pin_journey(holder, items):
    if enabled():
        holder[FLAG] = sorted({str(i.id) for i in items if i.quantity > 0 and i.equipped_slot
                               and i.durability > 0 and item_code(i)})
        holder[USED] = []

def worn(holder, items, code):
    if not isinstance(holder.get(FLAG), list):
        return False
    return any(str(i.id) in holder[FLAG] and i.quantity > 0 and i.equipped_slot
               and i.durability > 0 and item_code(i) == code for i in items)

def fresh(holder, code):
    return code not in holder.get(USED, ())

def mark(holder, code):
    if not fresh(holder, code):
        return False
    holder.setdefault(USED, []).append(code)
    # First property per committed action uses one short atmospheric line.
    holder.setdefault(NOTICE, PROPERTIES[code]["notice"])
    return True

def travel(holder, items, code, amount, *, minimum=0, cap=2):
    if amount > minimum and fresh(holder, code) and worn(holder, items, code):
        if mark(holder, code):
            return max(minimum, amount-cap)
    return amount

def active(loadout, condition, code):
    # Absence of marker in an older battle is an exact compatibility gate.
    if not loadout or loadout.get(FLAG) is not True:
        return False
    from . import gear_062
    if (loadout.get("weapon") or {}).get(FLAG) == code and condition.get("weapon",0):
        return True
    return any(p.get(FLAG)==code and p["condition"] > 0
               for p in gear_062.armor_pieces(loadout, condition))

def activate(holder, loadout, condition, code):
    return fresh(holder,code) and active(loadout,condition,code) and mark(holder,code)

def outgoing(holder, loadout, condition, *, hit, action, foe, intent, opening, previous_guard, enemy_hp, enemy_max, hp, max_hp):
    """Only real successful strikes, after normal armour/interrupt calculations."""
    if action not in ("attack","heavy"):
        holder.pop(ARMED,None)
        return hit
    armed = holder.pop(ARMED, None)
    armed = type(armed) is int and armed==holder.get("revision")
    if hit <= 0 or not loadout or not condition.get("weapon"):
        return hit
    unbraced = intent != "brace"
    candidates = [
        ("160_grip_club", action=="attack" and previous_guard and unbraced, 1),
        ("160_leech_spear", action=="attack" and foe=="pilot_leech" and unbraced, 2),
        ("160_marsh_crusher", action=="heavy" and 2*enemy_hp<=enemy_max and unbraced, 2),
        ("160_boundary_pike", opening and unbraced, 2),
        ("160_watch_cleaver", action=="attack" and 4*hp<=max_hp and unbraced, 2),
    ]
    for code, qualifies, damage in candidates:
        if qualifies and activate(holder,loadout,condition,code):
            hit += damage
            break
    if armed and active(loadout,condition,"160_hunter_buckler"):
        hit += 2
    return hit

def arm_guard(holder, loadout, condition):
    from . import gear_062
    if not loadout or loadout.get(FLAG) is not True or gear_062.shield_condition(loadout, condition) < 35 or not condition.get("weapon"):
        return
    if activate(holder,loadout,condition,"160_hunter_buckler"):
        holder[ARMED]=holder["revision"]+1

def reduction(holder,loadout,condition,code,amount,*,floor=0,cap=2):
    if amount>floor and activate(holder,loadout,condition,code):
        return max(floor,amount-cap)
    return amount

def append_notice(holder):
    if notice:=holder.get(NOTICE):
        holder["lastEvent"] = " · ".join(filter(None,(holder.get("lastEvent"),notice)))
    return holder
