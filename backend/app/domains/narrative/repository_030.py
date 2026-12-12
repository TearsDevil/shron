"""Use the character row lock for the chapter and its inventory effects."""
from fastapi.encoders import jsonable_encoder
from app.domains.narrative.story_engine_030 import StoryEngine030


def restore(char):
    return StoryEngine030.from_legacy_save(str(char.id), char.narrative or {})


def save(char, state, revision, position):
    char.narrative = {**(char.narrative or {}), "version": "0.3.0", "revision": revision, "position": position,
                      "narrative": jsonable_encoder(state)}
