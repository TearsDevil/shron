"""Strict publication gate for two-player authored stories.

Content graph validation is pure and independent of game state, economy and DB.
A missing transition is never repaired with an inferred or default outcome.
"""
from __future__ import annotations

from collections import defaultdict
from copy import deepcopy
from hashlib import sha256
from functools import lru_cache
import json
from pathlib import Path
from itertools import product
import re

# Existing recipient-gated markers from map_presence154. An author must choose
# the actual marker; legacy Drive region labels do not silently map to a route.
REGIONS = frozenset({
    "shelter", "overgrown_edge", "rotting_marsh", "burnt_graveyard", "ancient_sanctum",
    "swamp_gate", "belltower", "REG_045_BLACKWOODS", "REG_045_ROTTEN_MIRE",
    "REG_045_ABANDONED_GRAVEYARD", "REG_045_DEAD_VILLAGE", "REG_045_STONE_MEZHA",
    "REG_045_DROWNED_MILL", "REG_045_SHATTERED_IDOL_SHRINE", "REG_045_ROOT_RIFT",
})
_ID = re.compile(r"[A-Za-z][A-Za-z0-9_]{0,63}\Z")
_MAX_GRAPH_STATES = 4096


def require(condition, label):
    if not condition:
        raise ValueError(label)


def fields(row, keys, prefix, *, optional=()):
    require(isinstance(row, dict), prefix + ": object required")
    actual = set(row)
    needed = set(keys)
    require(needed <= actual <= needed | set(optional),
            prefix + f": missing or unsupported fields {sorted((needed - actual) | (actual - needed - set(optional)), key=str)}")


def literal(value, where, *, limit=1200):
    require(isinstance(value, str) and bool(value.strip()) and len(value) <= limit,
            where + ": nonempty bounded text required")
    require(not re.search(r"[{}<>\x00-\x08\x0b-\x1f\x7f]", value),
            where + ": unresolved variable or markup")


def ident(value, where):
    require(isinstance(value, str) and bool(_ID.fullmatch(value))
            and value.lower() not in {"default", "any"}, where + ": invalid explicit identifier")


def flag_list(values, where):
    require(isinstance(values, list) and len(values) <= 16, where + ": bounded flag list required")
    for value in values:
        ident(value, where)
    require(len(set(values)) == len(values), where + ": duplicate flag")
    return frozenset(values)


def _destination(transition, where, stage_count, endings, *, extras=()):
    require(isinstance(transition, dict), where + ": object required")
    require(("next" in transition) != ("ending" in transition), where + ": exactly one destination")
    key = "next" if "next" in transition else "ending"
    fields(transition, {key}, where, optional=extras)
    value = transition[key]
    require(type(value) is int and 0 <= value < stage_count if key == "next"
            else isinstance(value, str) and value in endings,
            where + ": unknown destination")
    return value


def destination(pair, flags):
    """First matching variant sees flags after this pair was applied."""
    flags = frozenset(flags) | frozenset(pair.get("flags", ()))
    for rule in pair.get("variants", ()):
        if flags.issuperset(rule["requires"]):
            return rule, flags
    return pair, flags


def validate(story):
    """Validate adapted schema, exact pair coverage and all reachable flag paths."""
    fields(story, {"id", "title", "regions", "minutes", "risk", "roles", "stages", "endings"}, "story")
    ident(story["id"], "story.id")
    literal(story["title"], "story.title", limit=100)
    literal(story["risk"], "story.risk", limit=280)
    regions = story["regions"]
    require(isinstance(regions, list) and bool(regions)
            and all(isinstance(r, str) and r in REGIONS for r in regions)
            and len(regions) == len(set(regions)), "story.regions: canonical map markers required")
    require(type(story["minutes"]) is int and 1 <= story["minutes"] <= 30, "story.minutes: range is 1..30")
    require(isinstance(story["roles"], list) and len(story["roles"]) == 2, "story.roles: exactly two")
    for role in story["roles"]:
        literal(role, "role", limit=80)
    require(story["roles"][0].strip().casefold() != story["roles"][1].strip().casefold(),
            "story.roles: roles must be distinct")
    stages, endings = story["stages"], story["endings"]
    require(isinstance(stages, list) and 1 <= len(stages) <= 12, "story.stages: bounded nonempty list required")
    require(isinstance(endings, dict) and 2 <= len(endings) <= 32, "story.endings: at least two distinct outcomes")
    for key, ending in endings.items():
        ident(key, "ending id")
        fields(ending, {"title", "text"}, key, optional={"chronicle", "results"})
        literal(ending["title"], key + ".title", limit=100)
        literal(ending["text"], key + ".text")
        if "results" in ending:
            pair = ending["results"]
            require(isinstance(pair, list) and len(pair) == 2, key + ": two personal outcomes required")
            for line in pair:
                literal(line, key + ".personal", limit=360)
            require(pair[0].strip().casefold() != pair[1].strip().casefold(), key + ": outcomes must be distinct")
        if "chronicle" in ending:
            literal(ending["chronicle"], key + ".chronicle", limit=360)

    all_variants = set()
    all_echoes = set()
    all_flags = set()
    referenced_flags = set()
    for i, stage in enumerate(stages):
        label = f"stage[{i}]"
        fields(stage, {"text", "private", "hints", "choices", "transitions"}, label, optional={"echoes"})
        literal(stage["text"], label)
        for key in ("private", "hints"):
            pair = stage[key]
            require(isinstance(pair, list) and len(pair) == 2, label + "." + key + ": two role fields required")
            for chunk in pair:
                literal(chunk, label + "." + key, limit=600)
        echoes = stage.get("echoes", [])
        require(isinstance(echoes, list) and len(echoes) <= 8, label + ": bounded consequences required")
        for j, echo in enumerate(echoes):
            fields(echo, {"requires", "text"}, label + ".echo")
            conditions = flag_list(echo["requires"], label + ".echo requires")
            require(bool(conditions), label + ": invisible condition")
            literal(echo["text"], label + ".echo text", limit=380)
            referenced_flags.update(conditions)
            all_echoes.add((i, j))
        choices = stage["choices"]
        require(isinstance(choices, list) and len(choices) == 2, label + ": exactly two choice groups")
        keys = []
        for options in choices:
            require(isinstance(options, list) and 2 <= len(options) <= 5, label + ": 2..5 choice options per role")
            keys.append(set())
            for option in options:
                fields(option, {"id", "label"}, label + ".choice")
                key = option["id"]
                ident(key, label + ".choice")
                require(key not in keys[-1], label + ": duplicate choice ID in one role")
                keys[-1].add(key)
                literal(option["label"], label + ".choice label", limit=120)
        expected = {f"{a}|{b}" for a, b in product(*keys)}
        pairs = stage["transitions"]
        require(isinstance(pairs, dict) and set(pairs) == expected,
                label + f": explicit ordered pairs required; missing={sorted(expected - set(pairs)) if isinstance(pairs, dict) else sorted(expected)}; "
                f"unsupported={sorted(set(pairs) - expected, key=str) if isinstance(pairs, dict) else []}")
        for key, rule in pairs.items():
            descriptor = label + "." + key
            _destination(rule, descriptor, len(stages), endings, extras={"flags", "variants"})
            all_flags.update(flag_list(rule.get("flags", []), descriptor))
            variants = rule.get("variants", [])
            require(isinstance(variants, list) and len(variants) <= 8, descriptor + ": bounded variant list required")
            earlier = []
            for j, variant in enumerate(variants):
                _destination(variant, descriptor + ".variant", len(stages), endings, extras={"requires"})
                conditions = flag_list(variant.get("requires"), descriptor + ".variant requires")
                require(conditions and not any(prev <= conditions for prev in earlier),
                        descriptor + ": empty or shadowed variant")
                earlier.append(conditions)
                referenced_flags.update(conditions)
                all_variants.add((i, key, j))
    require(len(all_flags | referenced_flags) <= 16, "story: no more than 16 flags")
    require(referenced_flags <= all_flags, "story: variants reference flags never set")

    # Each distinct (stage, flag set) reached by an actual pair is explored.
    pending = [(0, frozenset())]
    graph = {}
    covered_stages, covered_endings, covered_variants, covered_echoes = set(), set(), set(), set()
    effective = defaultdict(dict)
    while pending:
        i, flags = node = pending.pop()
        if node in graph:
            continue
        require(len(graph) < _MAX_GRAPH_STATES, "story: expanded flag graph is too large")
        covered_stages.add(i)
        outgoing = graph[node] = set()
        for j, echo in enumerate(stages[i].get("echoes", [])):
            if flags.issuperset(echo["requires"]):
                covered_echoes.add((i, j))
        for key, rule in stages[i]["transitions"].items():
            selected, next_flags = destination(rule, flags)
            for j, variant in enumerate(rule.get("variants", ())):
                if selected is variant:
                    covered_variants.add((i, key, j))
                    break
            if "ending" in selected:
                ending = selected["ending"]
                covered_endings.add(ending)
                effective[node][key] = ("ending", ending)
            else:
                target = (selected["next"], next_flags)
                outgoing.add(target)
                # Flags not referenced by any outcome do not make a branch real.
                effective[node][key] = ("next", selected["next"], next_flags & referenced_flags)
                if target not in graph:
                    pending.append(target)
    require(covered_stages == set(range(len(stages))), "story: unreachable stage")
    require(covered_endings == set(endings), "story: unreachable ending")
    require(covered_variants == all_variants, "story: unreachable variant")
    require(covered_echoes == all_echoes, "story: unreachable consequence cue")
    require(all(len(set(outcomes.values())) > 1 for outcomes in effective.values()),
            "story: choices have identical consequences at a reachable stage")
    # For each role, two authored options may not be globally interchangeable
    # at their stage, across every reachable flag state and partner choice.
    stage_views = defaultdict(list)
    for (i, _), outcomes in effective.items():
        stage_views[i].append(outcomes)
    for i, stage in enumerate(stages):
        choice_ids = [[option["id"] for option in role] for role in stage["choices"]]
        for role, mine in enumerate(choice_ids):
            indexes = []
            for choice in mine:
                indexes.append(tuple(
                    outcomes[f"{choice}|{peer}" if role == 0 else f"{peer}|{choice}"]
                    for outcomes in stage_views[i] for peer in choice_ids[1 - role]
                ))
            require(len(indexes) == len(set(indexes)),
                    f"stage[{i}]: indistinguishable options in role {role}")

    # No branch can remain inside a cycle; a later flag may legitimately break
    # a repeated stage, because flags are part of the identity of a vertex.
    indegree = dict.fromkeys(graph, 0)
    for targets in graph.values():
        for target in targets:
            indegree[target] += 1
    queue = [node for node, degree in indegree.items() if degree == 0]
    done = 0
    while queue:
        node = queue.pop()
        done += 1
        for target in graph[node]:
            indegree[target] -= 1
            if indegree[target] == 0:
                queue.append(target)
    require(done == len(graph), "story: reachable cycle")
    return story


PACKAGE_FILES = (
    "r2_marsh_a.json", "r2_marsh_b.json", "r2_ridge_a.json", "r2_ridge_b.json", "r2_universal.json",
)


def validate_campaign_story(story):
    """Publication gate: both preceding decisions can change the same final move."""
    validate(story)
    require(len(story["stages"]) == 3, "campaign: three native stages required")
    require(all("results" in ending for ending in story["endings"].values()), "campaign: missing personal outcomes")
    for i in (1, 2):
        require(bool(story["stages"][i].get("echoes")), f"campaign: stage {i} missing visible consequence")
    matrices = [stage["transitions"] for stage in story["stages"]]
    paths = {}
    for first, second, final in product(*[m.keys() for m in matrices]):
        a, f1 = destination(matrices[0][first], ())
        require(a.get("next") == 1, "campaign: first pair must lead into stage 2")
        b, f2 = destination(matrices[1][second], f1)
        require(b.get("next") == 2, "campaign: second pair must lead into stage 3")
        c, _ = destination(matrices[2][final], f2)
        require("ending" in c, "campaign: final pair must end")
        paths[first, second, final] = c["ending"]
    for i in (0, 1):
        for role in (0, 1):
            groups = defaultdict(set)
            for turns, ending in paths.items():
                # Lock the partner's choice and every other turn, including
                # identical final actions, then vary only one actor's earlier action.
                other = turns[i].split("|")[1 - role]
                groups[(tuple(turn for j, turn in enumerate(turns) if j != i), other)].add(ending)
            require(any(len(outcomes) > 1 for outcomes in groups.values()),
                    f"campaign: step {i + 1}, role {role + 1} cannot affect final")
    return story


@lru_cache(maxsize=4)
def _load_catalogue(root):
    result = {}
    for name in PACKAGE_FILES:
        target = Path(root) / "coop156" / name
        if not target.is_file():
            continue
        rows = json.loads(target.read_text(encoding="utf-8"))
        require(isinstance(rows, list), f"{name}: expected an array")
        for story in rows:
            validate_campaign_story(story)
            require(story["id"] not in result, "catalogue: duplicate story id")
            result[story["id"]] = story
    return result


def catalogue():
    from app.core.config import settings

    return _load_catalogue(settings.game_data_dir)


def fingerprint(story):
    return sha256(json.dumps(story, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()


@lru_cache(maxsize=4)
def _legacy_results_0847(root):
    """Archived result text only, pinned to exact known old and new hashes.

    Keep the original narrative for in-flight and finished 0.8.47 sessions.
    A future rules/choice change does not weaken the existing version guard:
    this compatibility record is usable only for the exact approved current
    fingerprint and an independently verified legacy fingerprint.
    """
    target = Path(root) / "coop156" / "compat_0847_results.json"
    if not target.is_file():
        return {}
    payload = json.loads(target.read_text(encoding="utf-8"))
    require(payload.get("schema") == 1, "coop156 compatibility schema")
    current = _load_catalogue(root)
    result = {}
    for code, row in payload["stories"].items():
        story = current.get(code)
        # Do not apply an old result patch to a changed future graph.
        if not story or fingerprint(story) != row["current"]:
            continue
        restored = deepcopy(story)
        for ending, pair in row["results"].items():
            require(ending in restored["endings"] and "results" in restored["endings"][ending],
                    "coop156 legacy ending")
            require(isinstance(pair, list) and len(pair) == 2, "coop156 legacy results")
            for line in pair:
                literal(line, "coop156 legacy personal result", limit=360)
            restored["endings"][ending]["results"] = pair
        require(fingerprint(restored) == row["legacy"], "coop156 compatibility fingerprint mismatch")
        result[(code, row["legacy"])] = (row["current"], restored)
    return result


def pinned_story_0847(story, version):
    from app.core.config import settings
    old = _legacy_results_0847(settings.game_data_dir).get((story["id"], version))
    return old[1] if old and old[0] == fingerprint(story) else None
