"""Presentation-only private SHR-ART-239. Every picture is scoped to one
admitted story/node or a committed terminal receipt; there is no client story
map and no inference of future consequences.
"""

ROOT = "/assets/art239-private/"
DEVILS = "ADV_232_DEVILS236"
SCENES = {
    (DEVILS, "S72"): "devils_01_osip_two_fires",
    (DEVILS, "S69"): "devils_03_third_mitten",
    (DEVILS, "S70"): "devils_04_dunyasha_mitka",
    (DEVILS, "S71"): "devils_04_dunyasha_mitka",
    (DEVILS, "S55"): "devils_06_kuzma_dog_tag",
    (DEVILS, "S25"): "devils_08_avdotya_ambush",
    (DEVILS, "S74"): "devils_10_avdotya_oles_spoons",
    (DEVILS, "S75"): "devils_10_avdotya_oles_spoons",
    (DEVILS, "S66"): "devils_14_devil_guest",
    ("ADV_232_CUCKOO", "2"): "cuckoo_02",
    ("ADV_232_CUCKOO", "4"): "cuckoo_04",
    ("ADV_232_ROOF", "2"): "roof_02",
    ("ADV_232_ROOF", "3"): "roof_03",
    ("ADV_232_MILK", "2"): "milk_02",
    ("ADV_232_MILK", "3"): "milk_03",
    ("ADV_164_04_EYES_MERCHANT", "L227_04_01"): "l227_04_01",
}
# S63's alternate ordinary paperwork has no speaking grandson. Only the
# authored voice testimony places him at the stump (see content235236).
CONDITIONAL = {
    (DEVILS, "S63"): ("voice", "devils_12_oles_testimony"),
}
# Not inferred from a button or the preview of a possible final. Exact
# committed ending marker and matching source stage and choice required.
FINALS = {
    (DEVILS, "S66", "C66_A", "F08"): "devils_14_devil_guest",
    (DEVILS, "S68", "C68_B", "F08"): "devils_14_devil_guest",
    (DEVILS, "S42", "C42_B", "F23"): "devils_15_wooden_horse",
}


def scene(story_id, stage, flags=()):
    conditional = CONDITIONAL.get((story_id, stage))
    if conditional and conditional[0] in flags:
        return ROOT + conditional[1] + ".webp"
    image = SCENES.get((story_id, stage))
    return ROOT + image + ".webp" if image else None


def result(story_id, stage, action_id, ending):
    image = FINALS.get((story_id, stage, action_id, ending))
    return ROOT + image + ".webp" if image else None
