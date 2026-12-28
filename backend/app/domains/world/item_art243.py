"""Illustrations of witnessed objects, not grants or new item templates.

The six actual gift materials are rendered independently by Goods.  All
entries below are established manuscript props or earned narrative mementos.
Only the server's committed encounter history may disclose an illustration.
"""

# (asset stem, player-facing caption, witnessed stages, committed choices,
#  required memento fact, completed endings required for that fact)
DEVILS = (
    ("aksinya_bone_comb", "Гребень Аксиньи", ("S54",), (), "", ()),
    ("buran_small_mitten", "Маленькая рукавица", ("S69",), (), "", ()),
    ("erofey_mittens", "Овчинные рукавицы", (), ("C17_A",), "", ()),
    ("avdotya_voice_shard", "Глиняный черепок", ("S81",), (), "", ()),
    ("oles_double_spoon", "Две ложки", ("S75",), (), "", ()),
    ("devil_birch_contract", "Обгоревшая береста", ("S07",), (), "", ()),
    ("devil_copper_seal", "Медная печать", ("S26", "S35"), (), "", ()),
    ("silver_hidden_pot", "Котелок под дубом", ("S39",), (), "", ()),
    ("kuzma_copper_glasses", "Медные очки без стёкол", ("S14", "S50"), (), "", ()),
    ("sacred_light_splinter", "Зажжённая щепа", (), ("C20_B",), "", ()),
    ("devil_broken_seal_r2", "Разбитая печать", (), ("C35_B",), "", ()),
    ("devil_mute_bell", "Колокольчик без языка", ("S39",), (), "", ()),
)
VILLAGE = (
    ("ustinya_bread", "Каравай", ("bread",), (), "", ()),
    ("wooden_bell_tongue", "Деревянный язык", (), ("tower3",), "", ()),
    ("caraway_crust", "Горбушка с тмином", (), ("baker2",), "", ()),
    ("ustinya_letter", "Письмо Устиньи", (), (), "letter235", ("Eone","Emorn")),
    ("ustinya_ribbon", "Лента дочери Назара", (), ("keeper3",), "", ()),
    ("bed_measuring_cord", "Шнур с узлом", (), ("elders1",), "", ()),
    ("grave_comb", "Гребень у могилы", (), ("wood2",), "", ()),
    ("silver_coat_clasp", "Серебряные застёжки", ("inside",), (), "", ()),
    ("watchman_buckle", "Пряжка", ("shift",), (), "", ()),
    ("bread_key", "Ключ из каравая", (), ("bread2",), "", ()),
    ("semyon_spoon", "Ложка Семёна", (), (), "spoon235", ("Erun","Eiron","Eload")),
    ("iron_bell_tongue", "Железный язык", (), ("sew1","sew2","news1"), "", ()),
)
MOTIFS = {"ADV_232_DEVILS236": DEVILS, "ADV_232_VILLAGE235": VILLAGE}


def known(story_id, saved):
    if story_id not in MOTIFS or not saved.get("firstSeenAt"):
        return []
    # This is the same durable history used by the native 233 chronicle.
    decisions = [*saved.get("decisions",()), *saved.get("lastDecisions",()),
                 *(d for a in saved.get("attempts227",()) for d in a.get("decisions",()))]
    stages = {d.get("stageId") for d in decisions} | {saved.get("stage")}
    choices = {d.get("choiceId") for d in decisions}
    endings = set(saved.get("endings",()))
    facts = set(saved.get("facts232",()))
    # On repeat admission the native engine clears facts232. A historical
    # memento can still be established by its exact committed receipt, never
    # merely by an author's planned flag or a generic ending title.
    history = {
        ending: [saved.get("endingProse239", {}).get(ending, "")]
        for ending in endings
    }
    if saved.get("lastEnding") in history and not saved.get("stage"):
        history[saved["lastEnding"]].extend(d.get("result","") for d in saved.get("lastDecisions",()))
    for attempt in saved.get("attempts227",()):
        if attempt.get("ending") in history:
            history[attempt["ending"]].extend(d.get("result","") for d in attempt.get("decisions",()))
    receipts = {
        "letter235": "В летописи осталось: Письмо Устиньи. Двадцать первая годовщина.",
        "spoon235": "В летописи осталось: Ложка Семёна.",
    }
    result = []
    for stem, label, seen, chosen, fact, completed in MOTIFS[story_id]:
        witnessed_fact = fact and (
            (fact in facts and endings.intersection(completed)
             and not saved.get("pendingEnding232"))
            or any(receipts[fact] in receipt for ending in completed for receipt in history.get(ending,()))
        )
        if stages.intersection(seen) or choices.intersection(chosen) or witnessed_fact:
            result.append({"src": f"/assets/items243-private/motif_{stem}.webp", "label": label})
    return result
