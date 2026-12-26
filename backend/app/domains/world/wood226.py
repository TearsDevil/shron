"""Incidental useful wood from actual authored regional outcomes.

No new journey, grant, random draw, API endpoint or repeating claim. Enrol a
new long route once at departure. The existing resolver owns the bag, receipt,
return/loss and accepted revision transaction. Each row matches the original
event/choice/outcome index; only authored outcomes with positive probability.
A previously started route keeps its original rules.
"""
from app.core.config import settings

# Extra wood from the scene, not a reward for declining the encounter.
# (material, quantity, observed prose). Alternatives with tools may produce
# better salvage; failures never produce a byproduct.
SALVAGE = {
    # Forest: already abundant branch & wood source; a small extra weathered
    # stick only when the existing action recovered timber.
    ("EVT_045_R1A_RM_03", "c3", 0): ("dry_branch", 2, "У подножия бугра из осоки торчали два сухих прута, пригодных для дела."),
    ("EVT_045_R1A_RM_04", "c1", 0): ("dry_branch", 2, "Из-под сухого борта удалось вытянуть два годных обломка."),
    ("EVT_045_R1A_RM_04", "c2", 0): ("dry_branch", 1, "На сухом борту нашлась крепкая щеплёная жердь."),
    ("EVT_045_R1A_RM_04", "c3", 0): ("dry_branch", 2, "В сухих камышах нашлись две крепкие выброшенные на берег ветки."),
    ("EVT_045_R1A_RM_05", "c1", 0): ("dry_branch", 2, "У старой гати нашлись две сухие рейки, не нужные для настила."),
    ("EVT_045_R1A_RM_05", "c2", 0): ("raw_firewood", 1, "На островке сохранилась сухая связка хвороста."),
    ("EVT_045_R1A_RM_06", "c1", 0): ("dry_branch", 2, "Вместе с сумой с берега удалось подобрать две уцелевшие сухие жердины."),
    ("EVT_045_R1A_RM_06", "c2", 0): ("dry_branch", 1, "У края кочки лежал сухой обломок оглобли."),
    ("EVT_045_R1A_RM_08", "c1", 0): ("dry_branch", 2, "На сухом краю омута сохранились два ольховых прута."),
    ("EVT_045_R1A_RM_10", "c1", 0): ("dry_branch", 2, "На сухом берегу удалось подобрать две застрявшие в кустах жерди."),
    ("EVT_045_R1A_RM_10", "c2", 0): ("dry_branch", 1, "На том берегу среди осоки нашёлся сухой прут."),
    ("EVT_045_R1A_RM_09", "c1", 0): ("raw_firewood", 1, "Под сухой рогожей остался маленький запас дров травника."),
    ("EVT_045_R1A_RM_09", "c2", 0): ("raw_firewood", 1, "Крыша рассыпалась; под ней сохранилась сухая связка хвороста."),
    ("EVT_045_AG_06", "c2", 0): ("dry_branch", 1, "У края телеги нашлась сухая отломанная спица."),
    ("EVT_045_DV_03", "c1", 0): ("raw_firewood", 1, "За утварью лежала растопка, не тронутая сыростью."),
    ("EVT_045_DV_08", "c2", 0): ("dry_branch", 2, "От сухой липовой доски сохранились два годных обломка."),
    ("EVT_045_DV_08", "c3", 0): ("dry_branch", 1, "Вместе с доской удалось подобрать крепкий прут."),
    ("EVT_045_SM_04", "c2", 0): ("raw_firewood", 1, "За очажной плитой хворост оказался сухим."),
    ("EVT_045_SM_07", "c2", 0): ("dry_branch", 1, "Из-под карниза удалось вытянуть сухой шест."),
    ("EVT_045_DM_08", "c1", 0): ("dry_branch", 1, "В сухой части лодки остался крепкий обломок жерди."),
    ("EVT_045_SIS_08", "c1", 0): ("dry_branch", 1, "На знакомой тропе нашёлся ещё один уцелевший сухой сук."),
    ("EVT_045_SIS_10", "c2", 0): ("wood_chips", 3, "Сухую стружку удалось собрать и убрать в мешок."),
    ("EVT_045_RR_07", "c1", 0): ("raw_firewood", 1, "У дозорного в сухой нише сохранился запас растопки."),
}
MARK = "wood226"


def pin(edge):
    if settings.enable_wood226:
        edge[MARK] = True


def reward(edge, event, choice, outcome):
    if not edge.get(MARK):
        return None
    # Call with the exact selected authored outcome from the native resolver;
    # identity disambiguates equivalent dictionaries.
    idx = next((i for i, row in enumerate(choice["outcomes"]) if row is outcome), None)
    if idx is None:
        return None
    return SALVAGE.get((event["id"], choice["id"], idx))

# One incidental stop on a substantive ordinary route. It consumes real
# energy; no progress count, direct payout, extra RNG, rare loot or repeat.
# The action can be taken only when already two existing events were resolved.
GATHER = "wood226:gather"
GATHER_COST = 6
GATHER_LABELS = {
    "REG_045_BLACKWOODS": "Подобрать сухие ветви у тропы",
    "REG_045_ROTTEN_MIRE": "Собрать сухой хворост на гриве",
    "REG_045_ABANDONED_GRAVEYARD": "Собрать сухие обломки у ограды",
    "REG_045_DEAD_VILLAGE": "Подобрать сухие жерди во дворе",
    "REG_045_STONE_MEZHA": "Собрать хворост под карнизом",
    "REG_045_DROWNED_MILL": "Подобрать сухие обломки выше воды",
    "REG_045_SHATTERED_IDOL_SHRINE": "Собрать сухие ветки за кругом",
    "REG_045_ROOT_RIFT": "Подобрать старые сухие подпорки",
}
