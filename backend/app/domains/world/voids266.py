"""One witnessed obstacle in the native expedition: no independent receipt or reward."""
from app.core.config import settings
from app.domains.world import attributes203, curse202, pack261
from app.domains.world.difficulty260 import stable_d20
from app.models.game import ItemCategory

EVENT = "EVT_045_R1A_RM_07"
TAP = "c266_listen"
MAP = "c266_compare"
MARK = "voids266"
RESOLVED = "FLAG_266_PILE_SHELTER_CHECKED"

def enabled():
    from app.domains.crafting import cudgel266
    return cudgel266.enabled() and len(settings.fate201_secret.encode()) >= 32

def pin(raw, edge):
    # Not retroactive: an expedition already in progress keeps its old choices.
    if enabled():
        edge[MARK] = {"turn": int(raw.get("road_turn", 0)), "journey": int(raw.get("journeys", 0))}

def active(raw, edge, event_id):
    return enabled() and event_id == EVENT and bool(edge.get(MARK)) and RESOLVED not in raw.get("road_flags", ())

def addendum(raw, edge, event_id):
    return (" Под одной сваей видна выемка, в которой собирается вода. "
            "На торце настила вырезаны две линии, расходящиеся к берегу.") if active(raw, edge, event_id) else ""

def choices(raw, edge, event_id):
    if active(raw, edge, event_id):
        # No shell-game UI metadata or hidden thresholds exposed by present().
        for aid, label, cost in (
            (TAP, "Простучать сваи и прислушаться", 6),
            (MAP, "Сопоставить насечки с очертаниями берега", 8),
        ):
            yield {"id": aid, "text": label, "_voids266": True,
                   "outcomes": [{"probability": 1, "stamina_cost": cost}]}

def working(char, edge, items):
    """Only the live equipped owned article available on this journey."""
    return next((i for i in curse202.suppress_weapon(char, pack261.items_available(edge,items))
                 if i.owner_char_id == char.id and i.hut_id == char.hut_id and i.category == ItemCategory.WEAPON
                 and i.template_code == "knotted_cudgel" and i.equipped_slot == "MAIN_HAND"
                 and i.quantity == 1 and i.durability > 0), None)

def encounter_context(edge,event_id):
    mark = edge[MARK]
    return f"road266:{mark['journey']}:{mark['turn']}:{event_id}"

def credited_strike(char,edge,items,damage,region=None):
    # A real paid strike that actually causes damage; once per witnessed obstacle.
    if enabled() and edge.get(MARK) and edge.get("encounter") and damage > 0:
        from app.domains.crafting import cudgel266
        if stick := working(char,edge,items):
            cudgel266.record_use(char, encounter_context(edge,edge["encounter"]), "road", item=stick,
                                 category="dangerous" if region and region.get("tier",0)>=3 else "ordinary",
                                 location=region.get("name") if region else None, opponent=region.get("enemy") if region else None)
            return stick

def die_for(char, edge):
    mark = edge[MARK]
    # The die is the same for alternative actions and all equipment tiers.
    return stable_d20(settings.fate201_secret, "voids266", char.id, mark["turn"], mark["journey"], EVENT)

def resolve(char, raw, edge, items, event, choice):
    if not choice.get("_voids266") or not active(raw,edge,event["id"]):
        return None, None
    from app.domains.crafting import cudgel266
    stick = working(char,edge,items) if choice["id"] == TAP else None
    if choice["id"] == MAP:
        modifier = min(5, attributes203.excess(char,"intellect") // 3)
    else:
        # A legend replaces, not stacks with, the ordinary implement bonus.
        modifier = (7 if cudgel266.has_voids(char) else 2) if stick is not None else 0
    die = die_for(char,edge)
    success = die == 20 or (die != 1 and die + modifier >= 13)
    outcome = {"probability": 1, "stamina_cost": choice["outcomes"][0]["stamina_cost"],
               "set_flags": [RESOLVED]}
    if success:
        outcome["loot_gain"] = ["RES_045_BITTER_WORMWOOD"]
        if choice["id"] == TAP:
            outcome["narrative"] = ("От лёгкого удара раздался пустой гул. У самой сваи обнаружилась "
                "выемка, в которой вода не достала до сухой полыни." if stick is not None else
                "Под ладонью отозвалась тонкая дощечка. За неплотной обшивкой уцелела щепоть сухой полыни.")
        else:
            outcome["narrative"] = ("Обходя святилище по направлению насечек, удалось найти выступ над водой. "
                                    "Там, в щели меж досок, уцелела сухая полынь.")
    else:
        outcome["narrative"] = ("Гул воды заглушил ответ дерева. Не найдя надёжной опоры, пришлось отойти от сваи."
                                 if choice["id"] == TAP else
                                 "Следы старого берега скрыты под водой. Не получилось уверенно восстановить путь; "
                                 "пришлось вернуться к кромке тропы.")
    # No training on a failed or repeated request. Wear still applies to
    # actual working implements that were used even if the attempt failed.
    if success and stick is not None:
        cudgel266.record_use(char, encounter_context(edge,EVENT), "piles", item=stick,
                             location="Гнилая топь", outcome="Укрытие найдено")
    return outcome, stick
