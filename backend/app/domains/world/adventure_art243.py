"""Closed SHR-ART-243 images. Exact scene, committed decision and ending only."""

ROOT = "/assets/art243-scenes-private/"
DEVILS = "ADV_232_DEVILS236"
SCENES = {
    "S07": "devils_05_yerofey_contract_r2",
    "S61": "devils_07_kuzma_inspection_r2",
    "S81": "devils_11_speaking_shard_r2",
    "S39": "devils_13_felix_treasure_r2",
}
# S71's footprints are discovered by looking through the window; the other
# approach only hears the repeated voice. S41's seal exists in the prose only
# when the last committed choice smashed it. Neither variant is a new fact.
CONDITIONAL = {
    "S71": ("S70", "C70_B", "devils_02_buran_door_r2"),
    "S41": ("S35", "C35_B", "devils_09_broken_seal_r2"),
}
FINALS = {
    ("S68", "C68_A", "F26"): "devils_16_puppy_boot_r2",
}


def scene(story_id, stage, decisions=()):
    if story_id != DEVILS:
        return None
    if conditional := CONDITIONAL.get(stage):
        previous, choice, image = conditional
        last = (decisions or ({},))[-1]
        if isinstance(last, dict) and last.get("stageId") == previous and last.get("choiceId") == choice:
            return ROOT + image + ".webp"
        return None
    image = SCENES.get(stage)
    return ROOT + image + ".webp" if image else None


def result(story_id, stage, action_id, ending):
    if story_id != DEVILS:
        return None
    image = FINALS.get((stage, action_id, ending))
    return ROOT + image + ".webp" if image else None
