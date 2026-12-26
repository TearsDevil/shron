"""Active-decision prison continuations for the existing 201 tale.

The only advancement boundary is an accepted resume of a previously committed
held ending. The parent operation/revision lock already guarantees exact
replay; GET never invokes this function. No clock or external queue is used.
All choices/outcomes remain in the native fate200 catalogue/resolver and use
its existing effect, custody, memory and Five Sparks transactions.
"""
from copy import deepcopy
import json
from pathlib import Path

ROOTS=tuple(f"D{i:02}" for i in range(1,13))
FIRST_DYNAMIC_AFTER=2
STATE="prisonR2"
RETURN_GATE="stockade_return208"
REMEMBERED_FLAGS=frozenset({"prison_shift_seen","prison_companion_helped","prison_warden_helped",
                            "prison_luka_work","prison_transfer_seen","prison_dispute_seen",
                            "prison_prior_betrayal","prison_betrayed_fedot"})
REPEATED_FORCE="prison_repeated_force"


def extend_catalogue(data, root):
    extension=json.loads((Path(root)/"pilots/wolfskins_prison203r2.json").read_text(encoding="utf-8"))
    if tuple(extension["continuation_roots"])!=ROOTS or tuple(s["id"] for s in extension["scenes"])!=ROOTS:
        raise ValueError("Invalid prison continuation roots")
    if set(extension["flags"])!=REMEMBERED_FLAGS|{REPEATED_FORCE}:
        raise ValueError("Invalid prison flags")
    # Keep ordinary P01 and all historical IDs. Only a *fresh* run after
    # documented captivity gets a separate, explicit choice to return.
    scenes=deepcopy(data["scenes"])
    first=next(s for s in scenes if s["id"]==data["start_scene"])
    gate={"eq":["flag."+RETURN_GATE,True]}
    for c in first["choices"]:
        if c["id"] in {"CP01_A","CP01_B","CP01_C"}:
            not_gate={"not":gate}
            c["guard"]={"all":[c["guard"],not_gate]} if c.get("guard") else not_gate
    first["choices"].append({
        "id":"CP01_RETURN208","label":"Снова идти к частоколу острога",
        "guard":gate,"sim_tags":["revisit"],
        "outcomes":[{"id":"OP01_RETURN208","priority":0,"weight":1,
            "result_text":"Ты сознательно сворачиваешь на старую дорогу к острогу. У частокола опять ходит караул.",
            "effects":[],"xp":0,"next_scene":"P04"}]})
    return {**data,"continuation_roots":list(ROOTS),"flags":[*data["flags"],*extension["flags"],RETURN_GATE],
            "scenes":[*scenes,*extension["scenes"]]}


def known_captivity(previous):
    """Recognize persisted actual custody or committed old prison decisions.
    Do not infer prior capture merely from a refusal or a released ending.
    """
    if not previous:return False
    if previous.get("captivity")=="held" or (previous.get("past") or {}).get("captured_stockade"):return True
    if any(x.get("holder","stockade")=="stockade" for x in (previous.get("custody") or {}).values()):return True
    return any(d.get("stageId") in {"S02","S03","S04","S05","S06",*ROOTS}
               for d in previous.get("decisions",()) if isinstance(d,dict))


def resume(run, previous, catalogue):
    """Derive next circumstance strictly from the committed prior held ending.

    If no old decision evidence exists, do not manufacture a failure. The
    previously committed active choice history is bounded to catalogue IDs
    and each count to 3; only actual recorded choices are considered.
    Returning to a released/free tale starts a new custody episode naturally
    (the ordinary init_run doesn't call this routine). No inventory is touched.
    """
    if previous.get("captivity")!="held" or previous.get("stage"):
        return
    choices={c["id"]:c for s in catalogue["scenes"] for c in s["choices"]}
    state=previous.get(STATE) or {}
    if not isinstance(state,dict):state={}
    prior_failures=state.get("failures",0)
    if type(prior_failures) is not int or not 0<=prior_failures<=len(ROOTS)+FIRST_DYNAMIC_AFTER-1:
        prior_failures=0
    raw_counts=state.get("choices")
    counts={k:min(3,v) for k,v in (raw_counts.items() if isinstance(raw_counts,dict) else ()) if k in choices and type(v) is int and v>0}
    committed=[d["choiceId"] for d in previous.get("decisions",()) if isinstance(d,dict) and d.get("choiceId") in choices]
    # The terminal record is written only after native choice settlement.
    # A legacy held save lacking a receipt/choice can still resume S03, but
    # neither its days offline nor missing history may increase this counter.
    failures=prior_failures
    from app.domains.world.fate200 import CAPTIVE_ENDINGS
    if previous.get("ending") in CAPTIVE_ENDINGS and committed:
        failures=min(len(ROOTS)+FIRST_DYNAMIC_AFTER-1,failures+1)
        for ident in set(committed):counts[ident]=min(3,counts.get(ident,0)+committed.count(ident))
    flags=set(previous.get("flags",()))&REMEMBERED_FLAGS
    if any(v>=2 and "force" in choices[k].get("sim_tags",()) for k,v in counts.items()):flags.add(REPEATED_FORCE)
    if counts.get("C04_C") or (previous.get("past") or {}).get("betrayed_onisim") or (previous.get("past") or {}).get("betrayed_prison") or any(v>0 and "betrayal" in choices[k].get("sim_tags",()) for k,v in counts.items()):
        flags.add("prison_prior_betrayal")
    index=max(0,failures-FIRST_DYNAMIC_AFTER+1)
    run[STATE]={"failures":failures,"phase":index,"choices":counts}
    if index:
        run["stage"]=ROOTS[index-1]
        run["flags"]=sorted(set(run.get("flags",()))|flags)
        # Preserve the actual trust earned/lost during this continuous episode
        # but not a value from a released and restarted storyline.
        tr=previous.get("trust",0)
        if type(tr) is int:run["trust"]=max(-3,min(3,tr))
    else:
        run["stage"]="S03"
    run["captivity"]="held"
