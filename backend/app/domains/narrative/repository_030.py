"""Use the character row lock for the chapter and its inventory effects."""
from fastapi.encoders import jsonable_encoder
from app.domains.narrative.story_engine_030 import StoryEngine030


def restore(char):
    raw = char.narrative or {}
    state = StoryEngine030.from_legacy_save(str(char.id), raw)
    # The existing shared-shelter admission already treats these accounts as
    # finished. Preserve their old history, but recognize Act II eligibility
    # without claiming that they actually played the current first-night scene.
    existing_resident = ((getattr(char,"onboarding_step",0) or 0) >= 5 and
                         (not (raw.keys() - {"_combat061"}) or raw.get("resident")))
    if "first_night_survived" not in state.server_flags and (
            state.chapter_completed or existing_resident):
        state.server_flags.add("legacy_prologue_access171")
    return state


def save(char, state, revision, position):
    char.narrative = {**(char.narrative or {}), "version": "0.3.0", "revision": revision, "position": position,
                      "narrative": jsonable_encoder(state)}
