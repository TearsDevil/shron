"""One-way entry from an admitted road choice into native Fate201 custody.

The road's accepted continuation stays in adventure164. Native prison run,
item custody rows, decisions, recovery and release remain authoritative.
No independent custody clock, inventory, death or replay ledger.
"""
from copy import deepcopy
from app.core.config import settings
from app.models.game import CharacterStatus
from app.domains.world import fate201, fate200, custody201, life153

GATE = "CUSTODY286_ENTRY"
CHOICE = "X284_AXE_08_C286"
ORIGIN = "custodyOrigin286"
MARK = "custody286"
SOURCE = "ADV_164_11_AXE"
STAGE = "X284_AXE_08"
NEXT = "X284_AXE_10"
# The road bridge only accepts specifically authored and pinned sources, not
# a generic effect submitted by arbitrary data or stale client commands.
ENTRIES = {
    "R366_LIGHT.2": ("ADV_366_RAID","R366_LIGHT","R366_AFTER","raid366"),
    "B04.3": ("ADV_336_BREAD","B04","B08","bread336"),
    "F11.7": ("ADV_325_FELIX_DEBT","F11","F08","debt332"),
    CHOICE: (SOURCE, STAGE, NEXT, "depth284"),
    "X288_SEAT_09_3": ("ADV_164_01_EXTRA_SEAT","X288_SEAT_09","X288_SEAT_26","depth288"),
}

def source(saved, story, choice_key, *, after=False):
    row=ENTRIES.get(choice_key)
    return bool(row and row[0]==story and saved.get(row[3]) is True
                and saved.get("stage")==row[2 if after else 1])


def append(stories):
    """Fixed append-only choice; original 284 data and IDs remain byte stable."""
    scene = next(s for s in stories[SOURCE]["scenes"] if s["id"] == STAGE)
    scene["choices"].append({
        "id": CHOICE, "label": "Выйти к людям в волчьих шкурах и потребовать свидетелей",
        "result_text": "Люди Радогора не стали слушать. Один перехватил твою руку, другой связал запястья. За их спинами лесоруб исчез в сторону пня; искать его придётся после острога.",
        "next_scene": NEXT, "ending_id": None, "requirements": [GATE],
        "effects": [{"type":"custody286"}], "set_flags": []
    })


def available(char, edge, saved, choice):
    """Presentation gate; authoritative run/actor checks under the write lock."""
    raw = char.narrative or {}
    entry=ENTRIES.get(choice.get("id"))
    return bool(entry and saved.get(entry[3]) is True and choice.get("next_scene")==entry[2]
                and saved.get("stage") in (entry[1],entry[2])
                and settings.enable_custody286 and fate201.enabled()
                and life153.enabled() and edge.get(life153.MARK)
                and isinstance(settings.fate201_secret, str) and len(settings.fate201_secret) >= 32
                and "region" in edge and char.onboarding_step >= 5 and char.hp > 0
                and not fate201.away(raw) and not life153.spirit(raw)
                and not raw.get("bed_sleep_until")
                and GATE in choice.get("requirements", ()))


async def enter(db, char, raw, edge, saved, story, choice):
    """Called after the choice/next stage is recorded, before road commit."""
    from app.domains.world import survival, coop156, wisdom266
    from app.domains.combat import coop_battle157
    from sqlalchemy import text
    import time
    survival.check(available(char, edge, saved, choice), "Путь сейчас закрыт")
    survival.check(source(saved,story["id"],choice["id"],after=True), "Неверная дорога к острогу")
    state = await fate201.read_state(db, char, lock=True)
    survival.check(not fate201.active(state.get("run")), "Сначала заверши текущее предание")
    if await db.scalar(text("SELECT to_regclass('public.shron_coop_actor156') IS NOT NULL")):
        actor = await coop156.actor_live(db, char.id)
        survival.check(not actor or actor["expires_at"] <= int(time.time()),"Сначала заверши совместную историю")
    if await db.scalar(text("SELECT to_regclass('public.shron_coop_battle_actor157') IS NOT NULL")):
        actor = await coop_battle157.actor_live(db, char.id)
        survival.check(not actor or actor["expires_at"] <= int(time.time()),"Сначала заверши совместный бой")
    state, _ = fate201.select_story(state, fate201.STORY)
    # Settle the one real completed/interrupted journey. Loot becomes native
    # inventory before capture and is subject to the same custody ledger.
    await survival.finish(db, char, raw, edge)
    raw["return_summary"][MARK] = True
    raw["return_summary"]["loot"] = []  # the prison inventory, not a home grant, is shown next
    raw["receipt"] = "Дорога прервана: тебя увели в острог. Добыча и вещи, если их забрали, теперь в описи."
    char.biography_log = [*char.biography_log[:-1], {**char.biography_log[-1], "text": raw["receipt"]}]
    char.narrative = raw
    await db.flush()
    items = await custody201.owned_items_for_custody(db, char, lock=True)
    held = await custody201.load_custody(db, char, lock=True)
    run = fate201.init_run(char,state.get("run"),held,fate201.STORY)
    run.update(stage="S02", ending=None, observed=[])
    run[ORIGIN] = {"story": story["id"], "choice": choice["id"], "stage": choice["next_scene"],
                   "revision": raw.get("revision", 0) + 1}
    if story["id"] in ("ADV_325_FELIX_DEBT","ADV_336_BREAD","ADV_366_RAID"):
        if story["id"]=="ADV_336_BREAD":
            from app.domains.world import bread336
            run["stage"]=bread336.ROOT
        prior=state.get("run")
        if prior and prior.get("ending") and not fate201.active(prior):run[ORIGIN]["savedWolf321"]=fate201.stored_run(prior)
    count = fate200.capture_items(char,run,items)
    await custody201.sync_custody(db,char,items,run["custody"])
    run["observed"] = [{"label":"Острог","text":f"Изъято вещей и стопок: {count}. Тебя привели на допрос."}]
    char.status = CharacterStatus.EXPEDITION
    state["revision"] += 1
    await fate201.save_state(db,char,state,run)
    raw.update(char.narrative)
    wisdom266.mark(raw,MARK)
    char.narrative = raw
    return count
