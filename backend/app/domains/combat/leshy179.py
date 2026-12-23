"""Shared authored encounter profile for the canonical Leshy-Kostolom.

The old 3–10-player autonomous raid reads its own immutable catalogue; this
profile is used only by the explicit solo/cooperative chapter VIII battles.
Names, tells and patterns are common; team targeting is a separate rule set.
"""
ID = "leshy_bonebreaker"
NAME = "Леший-Костолом"
HP = 174
BOUNDARIES = (116, 58)
CLUES = frozenset(("tactic_trees", "tactic_foot", "tactic_pause"))
PHASES = (
    ("Хозяин леса", ("leshy_support", "leshy_cleave", "leshy_sweep", "rest")),
    ("Корни помнят", ("leshy_root_grab", "leshy_stomp", "leshy_wood_shards", "rest")),
    ("Костолом", ("leshy_shatter", "leshy_ravage", "leshy_sweep", "rest")),
)
# Every intent telegraphs a readable physical tell before its response resolves.
# Tuple = label, contextual tip, raw incoming damage, counter actions.
INTENTS = {
    "leshy_support": ("Леший меняет опору", "Корни переставляют опорную ногу; обходи или отвлеки его.", 10, ("flank", "lure")),
    "leshy_cleave": ("Размашистый удар стволом", "Плечо отводится назад: уйди с широкой дуги удара.", 25, ("dodge", "flank")),
    "leshy_sweep": ("Подсечка ветвью", "Ветвь скребёт землю; защити ноги или уклонись.", 18, ("guard", "dodge")),
    "leshy_root_grab": ("Корни тянутся к ногам", "Землю вспучивает вокруг стоп: смени место или отскочи.", 12, ("flank", "dodge")),
    "leshy_root_crush": ("Корни стягиваются", "Оттяни ногу обходом или разрушь корень исправным оружием.", 22, ("flank", "heavy")),
    "leshy_stomp": ("Тяжёлый шаг", "Леший поднимает опору; укройся от выброса земли или обойди.", 24, ("cover", "flank")),
    "leshy_wood_shards": ("Летящие щепки", "Кора трещит и выгибается: прикрой лицо.", 17, ("cover", "guard")),
    "leshy_shatter": ("Костяной пролом", "Леший обнажает растрескавшуюся кору и сжимается перед рывком: уйди с линии.", 30, ("flank", "dodge")),
    "leshy_ravage": ("Обвал сучьев", "Сухие сучья поднимаются над головой: найди укрытие или подними щит.", 28, ("cover", "guard")),
    "rest": ("Леший переводит дух", "На миг тяжёлые корни перестают двигаться. Ударь или восстанови силы.", 0, ()),
}
HEAVY_TELLS = frozenset(("leshy_cleave", "leshy_stomp", "leshy_shatter", "leshy_ravage"))
CLUE_PRACTICE = {
    "leshy_support": ("tactic_trees", "По следам сломанных деревьев: обход или отвлечение опоры заставит его на миг потерять равновесие."),
    "leshy_stomp": ("tactic_trees", "Не полагайся на неподвижную опору: поднимется и земля вокруг неё."),
    "leshy_cleave": ("tactic_foot", "Как у продавленной земли: вес уже на опорной ноге. Ранний отход требует меньше сил; можно принять удар щитом."),
    "leshy_shatter": ("tactic_foot", "Вес уже перенесён, как у арки. Ранний отход требует меньше сил; можно принять удар щитом."),
    "leshy_ravage": ("tactic_foot", "Тяжёлая атака снова начинается с переноса веса."),
}


def pattern_intent(seed, phase, turn, *, ledge=False):
    """Readable deterministic cycles, not a random attack or outcome.
    Each four-action block contains its phase's three tells and one breath.
    The initial rotation is retained; later blocks vary order by seed/phase.
    Seed zero preserves the authored reference order used in legacy tests.
    """
    pattern = PHASES[phase-1][1]
    if seed:
        block = turn // len(pattern)
        offset = (seed + int(ledge)) % len(pattern)
        if phase != 1 or block:
            order = (0, 1, 2, 3) if (seed + block + phase) % 2 == 0 else (0, 2, 1, 3)
            offset = (seed + phase * (seed // 4) + block + int(ledge)) % len(pattern)
            return pattern[order[(offset + turn % len(pattern)) % len(pattern)]]
        return pattern[(offset + turn) % len(pattern)]
    return pattern[(turn + int(ledge)) % len(pattern)]


def intent(state):
    if state.get("rooted"):
        return "leshy_root_crush"
    if state.get("forcedBreath"):
        return "rest"
    return pattern_intent(state["seed"], state["phase"], state["phaseTurn"], ledge=state["route"] == "ledge")


def clue_set(raw):
    return sorted(CLUES.intersection(raw or ()))
