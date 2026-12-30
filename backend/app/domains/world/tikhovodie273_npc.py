"""Private art-only witness projection for the existing native city story.

A current committed stage or actual active combat is required. No actor,
inventories, story conditions or rewards are created or changed here.
"""
from app.core.config import settings

ROOT = "/assets/tikhovodie273-private/npc/"
STORY = "ADV_268_TIKHOVODIE"
MEASURER_STAGES = frozenset({"boss", "court", "fight", "court_after"})


def illustration(story_id, stage, saved):
    if story_id != STORY or not getattr(settings, "enable_tikhovodie273_art", False):
        return None
    battle = (saved or {}).get("battle268") or {}
    # A battle is authoritative: a Shishiga or unknown encounter cannot expose
    # a boss painting regardless of any stage/flag handed to this renderer.
    if battle:
        if battle.get("status") == "active" and battle.get("foe") == "city_measurer268":
            return ROOT + "measurer.webp"
        return None
    if stage in MEASURER_STAGES:
        return ROOT + "measurer.webp"
    # Stepán initially floats face down. This upright portrait belongs only
    # to the later list scene when the player has actually pulled him up.
    if stage == "r_names" and "FLAG_268_WITNESS" in (saved or {}).get("flags", ()):
        receipt = next((d for d in reversed((saved or {}).get("decisions", ()))
                        if d.get("stageId") == "r2"), {})
        accepted = {"01": "Цепь отлипла. Степан наконец увидел солнце.",
                    "02": "Петля подняла перевозчика и цепь на поверхность."}
        if (positive := accepted.get(receipt.get("choiceId"))) and receipt.get("result", "").startswith(positive):
            return ROOT + "boatman.webp"
    return None
