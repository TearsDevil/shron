"""Practice belongs to the same transaction as the item or expedition."""
import json
from app.core.config import settings

rules = json.loads((settings.game_data_dir / "workshop_043.json").read_text())
thresholds = rules["thresholds"]


def level(xp):
    return sum(xp >= limit for limit in thresholds)


def experience(char, job):
    return (getattr(char, "skills", None) or {}).get("profession_" + job, {}).get("exp", 0)


def train(char, job, amount):
    skills = dict(getattr(char, "skills", None) or {})
    xp = min(thresholds[-1], experience(char, job) + amount)
    skills["profession_" + job] = {"level": level(xp), "exp": xp}
    char.skills = skills


def stats(item):
    from app.domains.world import relic252
    exact=relic252.exact_stats(item)
    if exact is not None:return exact
    from . import cudgel266
    return cudgel266.stats_with_trait(item,(getattr(item, "genetics", None) or {}).get("stats", {}))


def tool(char):
    return next((i for i in char.items if i.equipped_slot == "BELT"
                 and i.template_code == "smith_hammer" and i.durability > 0), None)


def mastery(char, code):
    job, required = rules["recipes"][code]
    rank = level(experience(char, job))
    hammer = tool(char)
    bonus = round(stats(hammer).get("craft", 0)) if hammer else 0
    if hammer and hammer.durability * 3 < hammer.max_durability:
        bonus //= 2
    return job, rank, required, bonus


def patterns(snapshot):
    for code, recipe in snapshot.recipes_riddles.recipes.items():
        slots = recipe.slots
        for base in [slots.base, *rules["variants"].get(code, [])]:
            yield code, recipe, [base, slots.binding, slots.working_part]


def exact_recipe_preview(snapshot, recipe, slots, score, altar):
    """Read-only bounds for a native, no-catalyst assembly.

    Enumerate the actual quality roll/tier and the jitter endpoints used by
    craft_item. Perks follow the same slot priority and tier limit. Never
    sample randomness, mutate inventory or promise a particular roll.
    """
    q = snapshot.balance.crafting.quality_formula
    material_perks = []
    for i in (0, 2, 1):
        m = snapshot.get_material(slots[i]) if slots[i] else None
        if m and m.gene_perk and m.gene_perk not in material_perks:
            material_perks.append(m.gene_perk)
    outcomes = {}
    for rng in range(q.rng_min, q.rng_max + 1):
        rarity, tier = snapshot.resolve_rarity_tier(round(score + rng), False, altar)
        if rarity in outcomes:
            continue
        perks = [snapshot.get_perk(code) for code in material_perks[:tier.inherited_perks_count]]
        perks = [p for p in perks if p is not None]
        durability_bonus = sum(float(p.modifiers.get("durability_mult", 0)) for p in perks)
        damage_bonus = sum(float(p.modifiers.get("dmg_flat", 0)) for p in perks)
        def bound(key, base, jitter):
            value = base * tier.stat_multiplier * jitter
            if key in {"dmg_min", "dmg_max"}:
                value += damage_bonus
            return round(value, 2) if isinstance(base, float) or value < 10 else round(value)
        outcomes[rarity] = dict(
            durability=max(8, round(recipe.base_durability * tier.durability_multiplier * (1 + durability_bonus))),
            stats={k: [bound(k, v, .95), bound(k, v, 1.05)] for k, v in recipe.base_stats.items()},
            perks=[p.name for p in perks],
            active_skills=bool(tier.grants_active_skill and recipe.active_skills_pool),
        )
    rows = list(outcomes.values())
    if not rows:
        return None
    return dict(
        rarities=list(outcomes),
        stats={k: dict(minimum=min(min(r["stats"][k]) for r in rows),
                       maximum=max(max(r["stats"][k]) for r in rows))
               for k in recipe.base_stats},
        durability=dict(minimum=min(r["durability"] for r in rows), maximum=max(r["durability"] for r in rows)),
        perks=list(dict.fromkeys(name for r in rows for name in r["perks"])),
        active_skills=any(r["active_skills"] for r in rows),
    )


def book(char, snapshot, seer, altar):
    from app.domains.world import tikhovodie268_region
    q = snapshot.balance.crafting.quality_formula
    general = (char.skills or {}).get("crafting", {}).get("level", 1)
    catalog = []
    jobs = []
    for job, name in rules["names"].items():
        xp = experience(char, job)
        rank = level(xp)
        upcoming = sorted((n, snapshot.recipes_riddles.recipes[k].name)
                          for k, (j, n) in rules["recipes"].items()
                          if j == job and n > rank and k not in (char.unlocked_recipes or [])
                          and tikhovodie268_region.recipe_known(char,k))
        jobs.append(dict(id=job, name=name, rank=rank, xp=xp,
                         target=thresholds[rank] if rank < len(thresholds) else None,
                         next=f"{upcoming[0][1]} · ур. {upcoming[0][0]}" if upcoming else
                         ("Качество +1" if rank < len(thresholds) else "Мастер")))
    for code, recipe, slots in patterns(snapshot):
        if not tikhovodie268_region.recipe_known(char,code):
            continue
        job, rank, need, bonus = mastery(char, code)
        mats = [snapshot.get_material(k) for k in slots if k]
        from app.domains.world import curse202, attributes203
        from app.domains.hut.maintenance261 import bench_bonus
        score = bench_bonus(char) + sum(m.tier_value for m in mats) + general*q.skill_multiplier + rank-1 + bonus - curse202.craft_penalty(char) + attributes203.craft_bonus(char)
        cat = snapshot.get_material("bog_amber").tier_value + q.catalyst_rng_shift
        if seer:
            cat += q.seer_trait_catalyst_bonus
        def preview(extra):
            key = next((k for k in ("heal", "energy", "armor", "craft", "dmg_max",
                        "morok_resist_pct", "trap_yield_bonus") if k in recipe.base_stats), None)
            if not key:
                return None
            def bound(rng, jitter):
                _, tier = snapshot.resolve_rarity_tier(round(score+extra+rng), bool(extra), altar)
                return round(recipe.base_stats[key] * tier.stat_multiplier * jitter, 2)
            return dict(key=key, minimum=bound(q.rng_min,.95), maximum=bound(q.rng_max,1.05))
        catalog.append(dict(code=code, name=recipe.name, job=job, slots=slots,
                            need=1 if code in (char.unlocked_recipes or []) and code not in tikhovodie268_region.RECIPES else need,
                            forecast=preview(0), enhanced=preview(cat),
                            preview161=exact_recipe_preview(snapshot, recipe, slots, score, altar),
                            level=recipe.required_workbench_level, parts=[m.name for m in mats],
                            low=round(score+q.rng_min), high=round(score+q.rng_max),
                            catLow=round(score+cat+q.rng_min), catHigh=round(score+cat+q.rng_max),
                            slot=recipe.equipped_slot, stats=recipe.base_stats,
                            cost=[f"{snapshot.get_material(k).name} ×{n}" for k,n in recipe.repair_cost.items()]))
    # Existing versioned combat uses these exact template fallbacks only for
    # really equipped items with incomplete old genetics. Expose read-only
    # stats so a workshop comparison does not call an old coat "zero armour".
    from app.domains.combat.gear_062 import stats_for
    worn_stats = {str(item.id): stats_for(item) for item in char.items
                  if item.equipped_slot}
    return dict(jobs=jobs, catalog=catalog, worn_stats161=worn_stats)


def salvage_limit(count, ratio):
    return 0 if count < 2 else max(1, int(count * min(.6, ratio)))


def forage(item, area, roll):
    rule = rules["foraging"].get(item.template_code)
    if rule and item.equipped_slot and item.durability > 0 and rule[0] == area:
        if roll < min(.65, .3 + stats(item).get(rule[2], 0) / 100):
            return rule[1]


def benefits(gear):
    # Each occupied slot contributes once. A broken item keeps its slot but has no effect.
    unique = {i.equipped_slot: i for i in gear if i.equipped_slot and i.durability > 0}
    def total(key):
        return sum(stats(i).get(key, 0) for i in unique.values())
    def gene(item, key):
        return sum(p.get("modifiers", {}).get(key, 0)
                   for p in (getattr(item, "genetics", None) or {}).get("perks", []))
    damage = sum(stats(i).get("dmg_max", 0) *
                 (1 + gene(i, "melee_damage_pct") + gene(i, "armor_pierce_pct"))
                 for i in unique.values())
    ward = sum(gene(i, "morok_resist_pct") for i in unique.values())
    saving = sum(-gene(i, "stamina_cost_mult") for i in unique.values())
    return (min(.28, damage / 100 + total("trap_yield_bonus") / 200),
            min(.35, total("armor") * .035), min(.35, total("morok_resist_pct") / 100 + ward),
            min(.25, total("stamina_save_pct") / 100 + saving))
