import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from app.domains.narrative.story_engine_030 import PlayerNarrativeState, StoryEngine030
from app.domains.world.navigation_030 import (
    DEFAULT_CELLAR_1_NAVMESH,
    DEFAULT_IZBA_NAVMESH,
    can_transition_floor,
    segments_intersect,
)


def load_engine() -> StoryEngine030:
    cfg = json.loads((Path(__file__).resolve().parents[2] / "game_data/prologue_030.json").read_text(encoding="utf-8"))
    return StoryEngine030(cfg)


def test_segments_collinear_and_touching() -> None:
    assert segments_intersect((0.0, 0.0), (10.0, 0.0), (5.0, 0.0), (15.0, 0.0))
    assert segments_intersect((0.0, 0.0), (5.0, 5.0), (5.0, 5.0), (10.0, 0.0))
    assert not segments_intersect((0.0, 0.0), (4.0, 0.0), (5.0, 1.0), (5.0, 4.0))


def test_navigation_obstacles_walls_and_floor_transitions() -> None:
    # Invalid / wall coordinates rejected
    assert not DEFAULT_IZBA_NAVMESH.is_point_walkable((20.0, 150.0))
    # Obstacle (hatch frame) point rejected
    assert not DEFAULT_IZBA_NAVMESH.is_point_walkable((250.0, 685.0))
    # Route around obstacle exists
    path = DEFAULT_IZBA_NAVMESH.find_path((165.0, 675.0), (440.0, 675.0))
    assert path is not None and len(path) >= 3
    # Cellar workbench obstacle rejected
    assert not DEFAULT_CELLAR_1_NAVMESH.is_point_walkable((160.0, 680.0))
    # Floor transition gated by unlocked floor
    assert not can_transition_floor("izba", "cellar_1", set())
    assert can_transition_floor("izba", "cellar_1", {1})


def test_dialogue_node_guard_mutually_exclusive_and_idempotency() -> None:
    engine = load_engine()
    st = PlayerNarrativeState(player_id="p_test")

    # Cannot choose from non-active node
    bad_node = engine.choose_dialogue_option(st, "c_bad", "node_key_riddle", "search_key")
    assert not bad_node.ok and bad_node.error == "DIALOGUE_NODE_NOT_ACTIVE"

    # Valid choice updates node and trust once
    ok1 = engine.choose_dialogue_option(st, "c_1", "prologue_wake", "who_are_you")
    assert ok1.ok and ok1.elder_trust == 3 and ok1.current_dialogue_node == "node_who_are_you"

    # Mutually exclusive second choice on same node rejected
    dup_node = engine.choose_dialogue_option(st, "c_2", "prologue_wake", "need_to_leave")
    assert not dup_node.ok and dup_node.error == "DIALOGUE_NODE_NOT_ACTIVE"

    # Replay same command_id returns idempotent result without extra trust
    replay = engine.choose_dialogue_option(st, "c_1", "prologue_wake", "who_are_you")
    assert replay.ok and replay.idempotent_replay and replay.elder_trust == 3


def test_concurrent_stage_completion_and_no_duplicate_item_grant() -> None:
    engine = load_engine()
    st = PlayerNarrativeState(player_id="p_conc")
    engine.choose_dialogue_option(st, "d1", "prologue_wake", "where_am_i")
    engine.choose_dialogue_option(st, "d2", "node_where_am_i", "go_stove")
    engine.choose_dialogue_option(st, "d3", "node_stove_briefing", "confirm_stove")
    engine.record_server_action(st, "m1", "player_moved_once", grant_item=("luchina", 1))
    engine.record_server_action(st, "m1", "player_moved_once", grant_item=("luchina", 1))
    assert st.prologue_space.tutorial_items["luchina"] == 1

    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(lambda idx: engine.complete_active_stage(st, f"s1_{idx}", 1), range(4)))
    assert len(results) == 4
    assert st.active_stage == 2 and st.completed_stages == {1}
