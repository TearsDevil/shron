"""A read-only journal view derived from established story flags."""
from app.domains.world import mire063, ridge067


def public_chronicle(raw, view):
    """Only opened/current and recorded completed chapters enter the journal."""
    chapters = [{"id": "hearth", "state": "complete"}]
    mire = raw.get(mire063.KEY) or {}
    ridge = raw.get(ridge067.KEY) or {}
    mire_done = mire.get("status") == "complete" and mire.get("rewardStatus") == "granted"
    ridge_done = ridge.get("step") == "complete" and ridge.get("rewardGranted") is True
    mire_open = bool(view.get("mireStory") or (view.get("mire") or {}).get("stage"))
    ridge_open = bool(view.get("ridgeStory"))
    if mire_done or mire_open:
        chapters.append({"id": "mire", "state": "complete" if mire_done else "open"})
    if ridge_done or ridge_open:
        chapters.append({"id": "ridge", "state": "complete" if ridge_done else "open"})

    if view.get("edge"):
        active = "return" if view["edge"].get("complete") or view["edge"].get("mire") == "return" else "travelling"
    elif (view.get("ridgeStory") or {}).get("mustResume"):
        active = "ridge_resume"
    elif (view.get("mireStory") or {}).get("mustResume"):
        active = "mire_resume"
    elif ridge_open and ridge.get("step") == "report":
        active = "ridge_report"
    elif mire_open and mire.get("status") in {"report", "pending"}:
        active = "mire_report" if mire.get("status") == "report" else "mire_claim"
    elif view.get("recover", 0) > 0:
        active = "recover"
    elif ridge_open and not ridge_done:
        active = "ridge"
    elif view.get("mireStory") and not mire_done:
        active = "mire"
    elif (view.get("mire") or {}).get("stage") in {"brief", "prepare", "debrief"}:
        active = {"brief": "mire_talk", "prepare": "mire_legacy", "debrief": "mire_report"}[view["mire"]["stage"]]
    elif (view.get("roads") or {}).get("completed") == 0:
        active = "forest"
    else:
        active = "free"
    return {"chapters": chapters, "objective": active}
