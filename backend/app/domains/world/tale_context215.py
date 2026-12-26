"""Read-only reminder of a saved tale, never a look-ahead into its graph.

Only prose already committed to the current run's decisions/receipt and the
currently visible scene can enter this projection. No flags, conditions,
ending catalogue, choices, inventory forecasts or stored private metrics.
"""
from __future__ import annotations

import re
from collections.abc import Mapping

_MAX = 128
# Avoid abbreviation fragments, quotations with missing closing marks and
# split/truncated words. We prefer no sentence to inventing a missing one.
_SENTENCE = re.compile(r"[.!?…]+(?:[»”\"])?(?=\s|$)")


def _short_sentence(value: object) -> str | None:
    if not isinstance(value, str):
        return None
    clean = " ".join(value.split()).strip()
    sentence = None
    for match in _SENTENCE.finditer(clean):
        candidate = clean[:match.end()].strip()
        if candidate.count('«') == candidate.count('»') and candidate.count('"') % 2 == 0:
            sentence = candidate
            break
    if not sentence:
        return None
    if len(sentence) > _MAX or not re.search(r"[А-Яа-яЁё]", sentence):
        return None
    # Do not project partial direct speech, debug IDs or numeric combat logs.
    if sentence.count('«') != sentence.count('»') or sentence.count('"') % 2:
        return None
    if re.search(r"\b[A-Z][A-Z_\d]{2,}\b|\b[a-z]+_[a-z\d_]+\b|[+−]\d", sentence):
        return None
    return sentence


def _past_choice(value: object) -> str | None:
    if not isinstance(value, str):
        return None
    action = " ".join(value.split()).strip().rstrip('.!?…').strip()
    if not action or len(action) > 102 or not re.search(r"[А-Яа-яЁё]", action):
        return None
    # The verbatim accepted choice is safe even if its literary receipt is
    # too long to quote. No invented cause or outcome is added.
    if re.search(r"[.!?…«»\"]|\b[A-Z][A-Z_\d]{2,}\b", action):
        return None
    return f'Твой выбор: «{action}».'


def resume_context(run: Mapping | None, stage: Mapping | None) -> list[str]:
    """At most three short sentences; old incomplete records stay incomplete.

    Call only on GET/open of the current tale. POSTs and archive browsing
    intentionally do not show a resume reminder. The committed receipt is
    still displayed independently, including its exact numeric consequences.
    """
    if not isinstance(run, Mapping) or not (run.get('stage') or run.get('captivity') == 'held'):
        return []
    decisions = run.get('decisions')
    decisions = decisions if isinstance(decisions, (list, tuple)) else []
    history = [(row.get('result'), row.get('choice')) for row in decisions[-2:] if isinstance(row, Mapping)]
    receipt = run.get('receipt')
    if isinstance(receipt, Mapping) and receipt.get('text') not in [text for text, _ in history]:
        history.append((receipt.get('text'), receipt.get('choice')))
    # No reminder fabricated for a pristine start with no observed decision.
    seen = []
    for value, choice in history[-2:]:
        if sentence := (_short_sentence(value) or _past_choice(choice)):
            if sentence not in seen:
                seen.append(sentence)
    if not seen:
        return []
    # Direct quotations may contain more than one sentence. Prioritize the
    # latest actual result, keeping older facts in chronological order.
    # Count punctuation boundaries, not only array entries; keep whole prose.
    result = []
    allowance = 3
    for sentence in reversed(seen):
        cost = max(1, len(list(_SENTENCE.finditer(sentence))))
        if cost <= allowance:
            result.insert(0,sentence)
            allowance -= cost
    if result and isinstance(stage, Mapping) and (sentence := _short_sentence(stage.get('description'))):
        if sentence not in result and max(1,len(list(_SENTENCE.finditer(sentence)))) <= allowance:
            result.append(sentence)
    return result
