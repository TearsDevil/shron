"""A read-only journal view derived from established story flags."""
from app.domains.world import choices123, mire063, mire145, mire146, ridge067, secrets131, adventure164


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

    edge = view.get("edge") or {}
    if edge.get("buffyHut245"):
        active = "free"
    elif edge:
        spent_road = (edge.get("road") and not edge.get("mire") and not edge.get("event")
                      and not edge.get("enemy") and not edge.get("sideStory") and not edge.get("adventureOffer164") and edge.get("paths") == [])
        active = ("return" if not edge.get("event") and (
            edge.get("complete") or edge.get("mire") == "return" or spent_road
        ) else "travelling")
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
    book = {"chapters": chapters, "objective": active}
    if notes := view.get("voicesRead217"):
        book["voicesRead217"] = notes
    if chapter := mire145.overview(raw, view):
        book["chapter145"] = chapter
    if marsh := mire146.collection(raw):
        book["mire146"] = marsh
    if adventures := adventure164.chronicle(raw):
        book["adventure164"] = adventures
    if collected := secrets131.collection(raw):
        book["secrets131"] = collected
    if edge.get("buffyHut245"):
        if title := (edge.get("event") or {}).get("title"):
            book["detail"] = f"Разговор у очага: «{title}»."
        else:
            book["detail"] = "Разговор можно закончить и заняться своими делами."
    elif active == "travelling":
        if edge.get("enemy"):
            book["detail"] = ("Выбери: сражаться, пройти без боя или отступить."
                              if edge.get("ambushChoices") else "Разберись с засадой или отступи.")
        elif title := (edge.get("event") or {}).get("title"):
            book["detail"] = f"Реши, как поступить: «{title}»."
    elif active == "return" and not edge.get("complete") and not edge.get("mire"):
        book["detail"] = "Доступных троп не осталось. Отнеси находки в избу."
    if active.startswith("mire") and mire_open and (fact := mire063.keeper_discovery122(mire)):
        book["discovery"] = fact
    elif active.startswith("ridge") and ridge_open and (fact := ridge067.bell_discovery122(ridge)):
        book["discovery"] = fact
    elif active in {"travelling", "free"}:
        road_flags = raw.get("road_flags") or []
        if "FLAG_122_LANTERN_GUIDED" in road_flags and "FLAG_122_MIRE_CACHE_SEEN" not in road_flags:
            book["discovery"] = "Путник у фонаря указал на веху с янтарной зарубкой в Гнилой Топи."
    if "discovery" not in book and (known := choices123.latest(raw)):
        book["discovery"] = known
    return book
