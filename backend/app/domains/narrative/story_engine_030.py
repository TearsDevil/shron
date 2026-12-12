from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class PersonalPrologueSpace:
    """Отдельное личное пространство пролога новичка без влияния на общую избу (AUD2-030-06)."""
    stove_state: str = "COLD"
    hatch_state: str = "LOCKED"
    door_state: str = "CLOSED"
    workbench_state: str = "IDLE"
    unlocked_floors: set[int] = field(default_factory=set)
    tutorial_items: dict[str, int] = field(default_factory=dict)
    equipped_weapon: str | None = None
    transitioned_to_shared_izba: bool = False


@dataclass
class PlayerNarrativeState:
    player_id: str
    active_stage: int = 1
    completed_stages: set[int] = field(default_factory=set)
    chapter_completed: bool = False
    current_dialogue_node: str | None = "prologue_wake"
    in_personal_prologue: bool = True
    elder_trust: int = 0
    decisions: dict[str, str] = field(default_factory=dict)
    applied_trust_events: set[str] = field(default_factory=set)
    processed_command_ids: dict[str, dict[str, Any]] = field(default_factory=dict)
    server_flags: set[str] = field(default_factory=set)
    chronicle: list[dict[str, Any]] = field(default_factory=list)
    prologue_space: PersonalPrologueSpace = field(default_factory=PersonalPrologueSpace)


@dataclass(frozen=True)
class EngineCommandResult:
    ok: bool
    idempotent_replay: bool = False
    error: str | None = None
    active_stage: int = 1
    completed_stages: list[int] = field(default_factory=list)
    chapter_completed: bool = False
    current_dialogue_node: str | None = None
    in_personal_prologue: bool = True
    elder_trust: int = 0
    prologue_items: dict[str, int] = field(default_factory=dict)


class StoryEngine030:
    def __init__(self, config: dict[str, Any]) -> None:
        self.config = config
        self.stages_by_id: dict[int, dict[str, Any]] = {
            int(s["id"]): s for s in config.get("stages", [])
        }
        self.nodes: dict[str, dict[str, Any]] = (
            config.get("elder_borislav", {}).get("dialogue_nodes", {})
        )
        trust_cfg = config.get("elder_borislav", {}).get("trust_bounds", {})
        self.trust_min = int(trust_cfg.get("min", -20))
        self.trust_max = int(trust_cfg.get("max", 50))

    @classmethod
    def from_legacy_save(cls, player_id: str, legacy_payload: dict[str, Any]) -> PlayerNarrativeState:
        if legacy_payload.get("version") == "0.3.0" and "narrative" in legacy_payload:
            raw = legacy_payload["narrative"]
            ps_raw = raw.get("prologue_space", {})
            ps = PersonalPrologueSpace(
                stove_state=str(ps_raw.get("stove_state", "COLD")),
                hatch_state=str(ps_raw.get("hatch_state", "LOCKED")),
                door_state=str(ps_raw.get("door_state", "CLOSED")),
                workbench_state=str(ps_raw.get("workbench_state", "IDLE")),
                unlocked_floors=set(int(f) for f in ps_raw.get("unlocked_floors", [])),
                tutorial_items=dict(ps_raw.get("tutorial_items", {})),
                equipped_weapon=ps_raw.get("equipped_weapon"),
                transitioned_to_shared_izba=bool(ps_raw.get("transitioned_to_shared_izba", False)),
            )
            return PlayerNarrativeState(
                player_id=player_id,
                active_stage=int(raw.get("active_stage", 1)),
                completed_stages=set(int(x) for x in raw.get("completed_stages", [])),
                chapter_completed=bool(raw.get("chapter_completed", False)),
                current_dialogue_node=raw.get("current_dialogue_node"),
                in_personal_prologue=bool(raw.get("in_personal_prologue", False)),
                elder_trust=int(raw.get("elder_trust", 0)),
                decisions=dict(raw.get("decisions", {})),
                applied_trust_events=set(raw.get("applied_trust_events", [])),
                processed_command_ids=dict(raw.get("processed_command_ids", {})),
                server_flags=set(raw.get("server_flags", [])),
                chronicle=list(raw.get("chronicle", [])),
                prologue_space=ps,
            )

        if bool(legacy_payload.get("onboarding_completed", False)):
            return PlayerNarrativeState(
                player_id=player_id,
                active_stage=8,
                completed_stages={1, 2, 3, 4, 5, 6, 7, 8},
                chapter_completed=True,
                current_dialogue_node=None,
                in_personal_prologue=False,
                elder_trust=5,
                chronicle=[{"event": "MIGRATED_FROM_020", "note": "Странник уже освоился в избе до Чёрного Мора."}],
                prologue_space=PersonalPrologueSpace(transitioned_to_shared_izba=True),
            )

        return PlayerNarrativeState(player_id=player_id)

    def _snapshot(
        self,
        state: PlayerNarrativeState,
        ok: bool = True,
        replay: bool = False,
        error: str | None = None,
    ) -> EngineCommandResult:
        return EngineCommandResult(
            ok=ok,
            idempotent_replay=replay,
            error=error,
            active_stage=state.active_stage,
            completed_stages=sorted(state.completed_stages),
            chapter_completed=state.chapter_completed,
            current_dialogue_node=state.current_dialogue_node,
            in_personal_prologue=state.in_personal_prologue,
            elder_trust=state.elder_trust,
            prologue_items=dict(state.prologue_space.tutorial_items),
        )

    def start_dialogue(self, state: PlayerNarrativeState, node_id: str) -> EngineCommandResult:
        if node_id not in self.nodes:
            return self._snapshot(state, ok=False, error="UNKNOWN_DIALOGUE_NODE")
        # Dialogue entry conditions per node
        if node_id == "node_key_riddle" and "stove_lit" not in state.server_flags:
            return self._snapshot(state, ok=False, error="DIALOGUE_PREREQUISITE_STOVE_NOT_LIT")
        if node_id == "node_first_expedition_briefing" and "first_weapon_equipped" not in state.server_flags:
            return self._snapshot(state, ok=False, error="DIALOGUE_PREREQUISITE_WEAPON_NOT_EQUIPPED")
        state.current_dialogue_node = node_id
        return self._snapshot(state, ok=True)

    def choose_dialogue_option(
        self,
        state: PlayerNarrativeState,
        command_id: str,
        node_id: str,
        choice_id: str,
    ) -> EngineCommandResult:
        if command_id in state.processed_command_ids:
            return self._snapshot(state, ok=True, replay=True)

        if state.current_dialogue_node != node_id:
            return self._snapshot(state, ok=False, error="DIALOGUE_NODE_NOT_ACTIVE")

        if node_id in state.decisions:
            return self._snapshot(state, ok=False, error="MUTUALLY_EXCLUSIVE_CHOICE_ALREADY_MADE")

        node = self.nodes.get(node_id)
        if not node:
            return self._snapshot(state, ok=False, error="UNKNOWN_DIALOGUE_NODE")

        choice = next((c for c in node.get("choices", []) if c["id"] == choice_id), None)
        if not choice:
            return self._snapshot(state, ok=False, error="UNKNOWN_DIALOGUE_CHOICE")

        decision_key = f"{node_id}:{choice_id}"
        state.decisions[node_id] = choice_id
        if decision_key not in state.applied_trust_events:
            delta = int(choice.get("trust_delta", 0))
            state.elder_trust = max(self.trust_min, min(self.trust_max, state.elder_trust + delta))
            state.applied_trust_events.add(decision_key)

        flag = choice.get("consequence_flag")
        if flag:
            state.server_flags.add(str(flag))
        if node_id == "node_stove_briefing":
            state.server_flags.add("prologue_dialogue_done")

        nxt = choice.get("next_node")
        state.current_dialogue_node = str(nxt) if nxt else None

        state.chronicle.append({
            "type": "DIALOGUE_DECISION",
            "node_id": node_id,
            "choice_id": choice_id,
            "label": choice["label"],
        })
        state.processed_command_ids[command_id] = {"type": "dialogue", "node_id": node_id}
        return self._snapshot(state, ok=True)

    def record_server_action(
        self,
        state: PlayerNarrativeState,
        command_id: str,
        verified_flag: str,
        grant_item: tuple[str, int] | None = None,
    ) -> EngineCommandResult:
        if command_id in state.processed_command_ids:
            return self._snapshot(state, ok=True, replay=True)

        state.server_flags.add(verified_flag)
        if grant_item and verified_flag not in state.processed_command_ids:
            item_id, qty = grant_item
            # Prevent duplicate tutorial grants on replay
            if f"granted:{verified_flag}" not in state.server_flags:
                state.prologue_space.tutorial_items[item_id] = state.prologue_space.tutorial_items.get(item_id, 0) + qty
                state.server_flags.add(f"granted:{verified_flag}")

        state.processed_command_ids[command_id] = {"type": "flag", "flag": verified_flag}
        return self._snapshot(state, ok=True)

    def complete_active_stage(
        self,
        state: PlayerNarrativeState,
        command_id: str,
        stage_id: int,
    ) -> EngineCommandResult:
        if command_id in state.processed_command_ids:
            return self._snapshot(state, ok=True, replay=True)

        if state.chapter_completed:
            return self._snapshot(state, ok=False, error="CHAPTER_ALREADY_COMPLETED")

        if stage_id != state.active_stage:
            return self._snapshot(state, ok=False, error="STAGE_MISMATCH_NO_SKIPPING")

        stage_cfg = self.stages_by_id.get(stage_id)
        if not stage_cfg:
            return self._snapshot(state, ok=False, error="UNKNOWN_STAGE")

        required = set(stage_cfg.get("required_server_flags", []))
        missing = required - state.server_flags
        if missing:
            return self._snapshot(state, ok=False, error=f"MISSING_CONDITIONS:{','.join(sorted(missing))}")

        state.completed_stages.add(stage_id)
        state.chronicle.append({
            "type": "STAGE_COMPLETED",
            "stage_id": stage_id,
            "code": stage_cfg["code"],
            "title": stage_cfg["title"],
        })

        if stage_id >= max(self.stages_by_id.keys()):
            state.chapter_completed = True
            state.in_personal_prologue = False
            state.prologue_space.transitioned_to_shared_izba = True
        else:
            state.active_stage = stage_id + 1
            if stage_id == 2:
                state.current_dialogue_node = "node_key_riddle"
            elif stage_id == 5:
                state.in_personal_prologue = False
                state.prologue_space.transitioned_to_shared_izba = True
                state.current_dialogue_node = "node_first_expedition_briefing"

        state.processed_command_ids[command_id] = {"type": "stage", "stage_id": stage_id}
        return self._snapshot(state, ok=True)
