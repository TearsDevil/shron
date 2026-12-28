"""Act II, first expedition. State is additive; caller locks rows and commits."""
from collections import Counter
import time

from app.domains.world import expedition as road, survival as core, curse202
from app.models.game import CharacterStatus, ItemCategory

KEY = "mire060"
REGION_ID = "REG_045_ROTTEN_MIRE"
INDEX = next(i for i, region in enumerate(road.regions) if region["id"] == REGION_ID)
REGION = road.regions[INDEX]
PILE = "EVT_060_MIRE_BOUNDARY_PILE"
SUCCESS_OUTCOMES = {"A_FULL", "B_PARTIAL"}
CLUE_ID = "clue_starosta_pile_found"
BRIEF = "На сапоге болотная слизь. Проверь осевшую гать: на свае должны быть межевая зарубка и старый ремень старосты."
OUTCOMES = {
    "A_FULL": ("Добыта весть и сырьё", "Жив, с дубом и с вестью. Значит, свая ещё держится. Пора готовить погреб под общие припасы."),
    "B_PARTIAL": ("Ранение и часть добычи", "Досталось тебе на гати. Перевяжись у огня. Ремень и дуб здесь — дело сделано."),
    "C_RETREAT": ("Отступление с гати", "Умный поворот лучше глупой могилы. Подлатаешь обувь, возьмёшь огонь — и снова пойдёшь."),
    "D_DEFEAT": ("Поражение в трясине", "Еле вытянули тебя с тропы. Отлежись, сними озноб. Ищи сухой край настила у старых свай."),
}
CHOICES = {
    "mire:force": "Срубить и осмотреть сваю, пока не затянуло",
    "mire:light": "Подсветить тину и снять ремень без лишнего шума",
    "mire:listen": "Прислушаться к знаку и проверить воду",
    "mire:retreat": "Отступить к сухой тропе",
}
ANSWERS = {
    "mire:brief:cautious": ("CAUTIOUS", "Выщербленную сваю и старый ремень. Свет на гати может спасти тебе жизнь."),
    "mire:brief:daring": ("DARING", "Не горячись. В трясине сила без оглядки тонет первой."),
}


def eligible(raw, flags):
    return bool({"first_night_survived","legacy_prologue_access171"} & set(flags)) and not road.lock(raw, REGION)


def state(raw, flags, trust):
    if not eligible(raw, flags) or raw.get("edge") or raw.get("room", "izba") != "izba":
        return None
    data = raw.get(KEY, {})
    stage = data.get("state", "brief")
    result = {"stage": stage, "attempt": data.get("attempt", 0), "known": bool(data.get("known")),
              "clue": bool(data.get("clue"))}
    if result["clue"]:
        result["clueId"] = CLUE_ID
    if stage == "brief":
        result["text"] = BRIEF
    elif stage == "debrief":
        outcome = data["outcome"]
        label, line = OUTCOMES[outcome]
        intro = ("Я ждал тебя. " if trust >= 3 else "")
        result.update(outcome=outcome, label=label, text=intro + line, receipt=data["receipt"])
    elif stage == "goal":
        result["text"] = "Укрепи сруб и собери общий запас для Мясницкого погреба. Ярус по-прежнему открывается через общину."
    else:
        result["text"] = data.get("reply", "Осмотри экипировку и соберись к старой гати.")
    return result


def boost(char, raw, trait, trust):
    traits = dict(char.traits or {})
    traits[trait] = traits.get(trait, 0) + 1
    char.traits = traits
    raw["trust_delta"] = raw.get("trust_delta", 0) + trust


def at_home(char, raw, action):
    data = dict(raw.get(KEY, {}))
    if action in ANSWERS:
        core.check(not data, "Борислав уже рассказал о гати")
        trait, reply = ANSWERS[action]
        boost(char, raw, trait, 1)
        raw[KEY] = {"state": "prepare", "reply": reply, "attempt": 0}
    elif action in {"mire:debrief", "mire:debrief:ask"}:
        core.check(data.get("state") == "debrief", "Нет нового итога для Борислава")
        outcome = data["outcome"]
        if outcome in SUCCESS_OUTCOMES:
            trait = ("SEER" if data.get("clue") else "CAUTIOUS") if action.endswith(":ask") else "FOLKSY"
            boost(char, raw, trait, 2 if outcome == "A_FULL" else 1)
            data.update(state="goal")
        else:
            # Retryable outcomes only give advice. Rewarding each debrief
            # would let the player level traits and trust by retreating.
            data.update(state="prepare", reply="У печи можно восстановиться. Подготовь обувь, свет и перевязку, затем возвращайся к гати.")
        raw[KEY] = data
    else:
        core.check(False, "Борислав сейчас не ждёт такого ответа")


def start(raw, edge, items, *, warm):
    data = dict(raw.get(KEY, {}))
    core.check(data.get("state") == "prepare", "Сначала поговори с Бориславом")
    # Same stable index, availability, equipment and existing short-road guard.
    road.start(raw, edge, f"road:{INDEX}:0", items)
    data.update(state="active", attempt=data.get("attempt", 0) + 1)
    data.pop("outcome", None)
    data.pop("receipt", None)
    raw[KEY] = data
    edge.update(mire="approach", mire_warm=warm, mire_light=usable_torch(items), limit=1, notice="Старая гать впереди. Ищи сухой край настила.")


def usable_torch(items):
    return any(i.template_code == "hearth_torch" and i.quantity > 0 and i.durability > 0 for i in items)


def present(char, edge):
    visible = road.present(char, edge)
    visible.update(mire=edge["mire"], paths=[], camp=False, complete=False)
    for row in visible["mapVisited163"]:
        if row["id"] == PILE:
            row.update(title="Осевшая гать и межевая свая",regionId=REGION_ID)
    if edge["mire"] == "approach":
        visible["paths"] = [{"id": "mire:approach", "name": "Старая гать"}]
    elif edge["mire"] == "pile":
        if not edge.get("noticeWithinEvent153"):
            visible["notice"] = ""
        visible["event"] = {
            "id": PILE, "clueId": CLUE_ID,
            "title": "Осевшая гать и межевая свая",
            "description": "Чёрная вода пузырится под накренившейся сваей. В старой зарубке зажат ремень старосты. Тянет сладковатым угаром.",
            "choices": [dict(id=k, label=v, stamina_cost=0 if k=="mire:retreat" else cost(edge),
                             unavailable="Недоступно" if k=="mire:light" and not edge.get("mire_light") else "")
                        for k, v in CHOICES.items()],
        }
    else:
        visible["mireOutcome"] = edge["mire_result"]
        visible.pop("event", None)
    return visible


def cost(edge):
    return road.step_cost(edge) + 1


def add_slime(edge):
    # This canonical drop exists in drops.json, not materials_genes.json.
    entry = edge["bag"].setdefault("marsh_slime", {"name":"Болотная слизь","category":"RESOURCE","qty":0})
    entry["qty"] += 1


async def advance(db, char, raw, edge, action, house, *, items=None):
    from app.domains.combat import traits169
    edge.pop("noticeWithinEvent153", None)
    data = raw[KEY]
    if action in {"home", "mire:return"}:
        await core.finish(db, char, raw, edge, lost_on_return=edge.get("mire_loss", 0), mire_house=house)
        return
    items = await core.inventory(db, char) if items is None else items
    road.refresh(items, edge)
    if action in ("mend",) or action.startswith("use:"):
        await road.use(db, char, raw, edge, items, action)
        road.refresh(items, edge)
        return
    if edge["mire"] == "approach":
        core.check(action == "mire:approach", "Сначала дойди до гати")
        amount = road.step_cost(edge)
        core.check(char.stamina >= amount, "Не хватает сил")
        char.stamina -= amount
        road.wear(items, char=char, movement=True)
        data["known"] = True
        edge.update(mire="pile", visited=[PILE], notice="")
        return
    core.check(edge["mire"] == "pile" and action in CHOICES, "Этот выбор недоступен")
    if action == "mire:retreat":
        sacrifice = next((i for i in items if i.category == ItemCategory.CONSUMABLE and
                         i.template_code in {"trail_ration", "dried_catch"} and i.quantity > 0), None)
        if sacrifice:
            sacrifice.quantity -= 1
            if not sacrifice.quantity:
                await db.delete(sacrifice)
        edge.update(mire="return", mire_result="C_RETREAT",
                    notice="Оставил припас в трясине и вышел на сухую тропу." if sacrifice else "Отошёл по сухому краю настила.")
        road.refresh(items, edge)
        return
    amount = cost(edge)
    core.check(char.stamina >= amount, "Не хватает сил")
    char.stamina -= amount
    gear = road.equipped(curse202.suppress_weapon(char,items))
    traits = char.traits or {}
    weapon = any(i.category == ItemCategory.WEAPON and i.quality_score >= 50 for i in gear)
    torch = usable_torch(items)
    core.check(action != "mire:light" or torch, "Нужен целый факел")
    boots = any(i.template_code in {"bast_lapti","marsh_boots"} for i in gear)
    healing = any(i.template_code in {"field_wrap","tonic","antivenom"} and i.quantity > 0 for i in items)
    chosen = {"mire:force": (weapon, "DARING"), "mire:light": (torch, "CAUTIOUS"),
              "mire:listen": (max(traits.get("SEER", 0), traits.get("FOLKSY", 0)) >= 2, "SEER")}
    ready, trait = chosen[action]
    weather = 0 if edge.get("mire_warm") else 2
    preparation = int(boots) + int(healing) + int(traits.get(trait,0)>=2)
    harm = max(3, (5 if ready else 13) + weather - 2*preparation)
    wear = 0
    # Perform the actual work once, irrespective of its result. A torch
    # may be held in the backpack in this historical story.
    if action == "mire:force" and weapon:
        road.wear(items, char=char, weapon=True)
    elif action == "mire:light":
        torch_item = next(i for i in items if i.template_code == "hearth_torch" and i.quantity > 0 and i.durability > 0)
        torch_item.durability = max(0, torch_item.durability - curse202.wear(char,1))
    if ready and char.hp > harm:
        outcome = "A_FULL"
        core.add_material(edge, "bog_oak", 2)
        add_slime(edge)
        notice = "Свая держится. Ремень снят, а крепкий дуб найден."
    else:
        harm=traits169.travel(edge,items,"160_road_coat",harm,minimum=1)
        char.hp -= harm
        road.wear(items, extra=2, char=char, armor=True, movement=True)
        add_slime(edge)
        if char.hp <= 0:
            from app.domains.world.decision_receipt163 import PROSE
            edge[PROSE] = "Верёвка порвалась. Трясина оставила тебе рану."
            await core.finish(db, char, raw, edge, True)
            return
        outcome = "B_PARTIAL"
        wear = core.lose(edge["bag"], .5, edge=edge)
        core.add_material(edge, "bog_oak", 1)
        edge["wounds"] = 1
        notice = f"Верёвка порвалась. У тебя рана (−{harm} здоровья), но ремень и кусок дуба у тебя."
    from app.domains.world.decision_receipt163 import PROSE
    edge[PROSE] = notice if outcome=="A_FULL" else "Верёвка порвалась. У тебя рана, но ремень и кусок дуба у тебя."
    edge.update(mire="return", mire_result=outcome, mire_loss=wear, solved=1, notice=notice)
    road.refresh(items, edge)


def settle(char, raw, edge, defeated, house):
    data = raw[KEY]
    outcome = "D_DEFEAT" if defeated else edge.get("mire_result", "C_RETREAT")
    success = outcome in SUCCESS_OUTCOMES
    core.check(data.get("state") == "active", "Итог похода уже записан")
    data.update(state="debrief", outcome=outcome, clue=bool(data.get("clue") or success))
    if defeated:
        char.has_chill = True
    if success:
        # Distinct fixed contribution, not subtracted from the bag receipt.
        core.check(house is not None, "Не удалось сверить общий ларь")
        unit = "marsh_slime" if outcome == "A_FULL" else "bog_oak"
        stock, flags = dict(house.shared_storage or {}), dict(house.world_flags or {})
        gifts = dict(flags.get("gifts", {}))
        key = str(char.id)
        gifts[key] = gifts.get(key, 0) + 1
        line = f"{char.name} · вклад с осевшей гати"
        flags.update(gifts=gifts, community_rev=flags.get("community_rev", 0) + 1,
                     chronicle=[line, *flags.get("chronicle", [])[:11]],
                     ledger053=[{"line":line,"delta":{unit:1}}, *flags.get("ledger053", [])[:19]])
        stock[unit] = stock.get(unit, 0) + 1
        house.shared_storage, house.world_flags = stock, flags
        data["shared"] = {"code":unit,"quantity":1}
    else:
        data.pop("shared", None)
    return OUTCOMES[outcome][0]


def save_receipt(char, raw):
    data = raw[KEY]
    result = raw["return_summary"]
    result.update(mireOutcome=data["outcome"], transactionId=f"mire060:{char.id}:{data['attempt']}",
                  injured=data["outcome"] in {"B_PARTIAL","D_DEFEAT"})
    if data.get("shared"):
        result["community"] = data["shared"]
    data["receipt"] = dict(result)
