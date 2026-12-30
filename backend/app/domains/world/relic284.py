"""Single personal keepsake in the same transaction as the last decision."""
import uuid

from app.models.game import Item, ItemCategory, ItemRarity

DATA = {
    "284_bell": ("amber_ward_talisman", "Колокол «Пятая ладонь»",
                 dict(heavy=dict(morok_resist_pct=35, chill_resist_pct=10),
                      soft=dict(morok_resist_pct=15, chill_resist_pct=30))),
    "284_blade": ("iron_cleaver", "Скобель «Два берега»",
                  dict(heavy=dict(dmg_min=20, dmg_max=28, speed_bonus=0),
                       soft=dict(dmg_min=16, dmg_max=24, speed_bonus=0.10))),
}


def identity(owner):
    # Both variants occupy a single immutable claim.
    return uuid.uuid5(uuid.NAMESPACE_URL, "shron:284:" + str(owner))


def authentic(item):
    g = getattr(item, "genetics", None) or {}
    entry = DATA.get(g.get("equipment160"))
    owner = getattr(item, "owner_char_id", None)
    return bool(entry and owner and item.id == identity(owner)
                and g.get("binding284") == str(item.id) and item.quantity == 1
                and item.template_code == entry[0] and g.get("custom_name") == entry[1]
                and g.get("finish284") in entry[2]
                and g.get("stats") == entry[2][g["finish284"]])


async def issue(db, char, state, finish, history):
    from app.core.game_data import game_data_manager
    from app.domains.world import floor172
    code = "284_" + state["gift"]
    base, title, variants = DATA[code]
    ident = identity(char.id)
    floor172.require("claim" not in state and await db.get(Item, ident) is None,
                     "Узел уже разобрали.")
    row = game_data_manager.current.recipes_riddles.recipes[base]
    meta = dict(rarity="LEGENDARY", history=history, source="Нижняя улица",
                unique=True, protected=True, repair_cost={k: 2*v for k, v in row.repair_cost.items()})
    g = dict(equipment160=code, equipment160Meta=meta, protected=True, custom_name=title,
             binding284=str(ident), finish284=finish, stats=dict(variants[finish]))
    db.add(Item(id=ident, owner_char_id=char.id, hut_id=char.hut_id, template_code=base,
                quantity=1, category=ItemCategory(row.category), equipped_slot=None,
                max_durability=row.base_durability, durability=row.base_durability,
                genetics=g, quality_score=80, rarity=ItemRarity.ENCHANTED))
    state.update(claim=str(ident), finish=finish)
