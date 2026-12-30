"""A read-only receipt of one accepted travel decision. Never replay effects."""
from collections import Counter
import re
from sqlalchemy import inspect as sqlinspect

KEY = "decisionResult163"
PROSE = "_decisionProse163"

def locate(public, action):
    """Use only the already admitted, previously visible choice."""
    if not public:
        return None
    from app.domains.world import legacy155
    if action in legacy155.ACTIONS and public.get("remains155") and public["remains155"].get("status") in legacy155.PENDING:
        return dict(title="Наследие погибших", choice="Обыскать останки" if action==legacy155.SEARCH else "Пройти мимо", category="event")
    event = public.get("event") or {}
    title = event.get("title") or public.get("title") or "На тропе"
    selected = next((c for c in event.get("choices", []) if c["id"] == action), None)
    if selected:
        return dict(title=title, choice=selected["label"], eventId=event.get("id"), category="event")
    if action == "strike" and public.get("enemy"):
        return dict(title=title, choice="Ударить", category="event")
    if action == "retreat" and (event or public.get("enemy")):
        return dict(title=title, choice="Отступить", eventId=event.get("id"), category="event")
    if action=="camp_steam":
        return dict(title="На привале",choice="Прогреть берёзовую припарку",category="event")
    if action in ("camp", "mend"):
        return dict(title="На привале", choice="Разбить лагерь" if action=="camp" else "Подлатать снаряжение", category="event")
    if action.startswith("use:"):
        supply = next((i for i in public.get("supplies", []) if "use:"+i["id"] == action), None)
        if supply:
            return dict(title="Походные припасы", choice=supply["name"], category="event")
    ambush = next((c for c in public.get("ambushChoices", []) if c["id"]==action), None)
    if ambush:
        return dict(title="Засада на тропе", choice=ambush["label"], category="event")
    if (offer := public.get("woodGather226")) and offer.get("id") == action:
        return dict(title="Хворост у тропы", choice=offer["name"], category="event")
    if action == "explore" and public.get("area") and not (event or public.get("enemy") or public.get("exhausted")):
        return dict(title=title, choice="Идти по следу", category="path")
    path = next((p for p in public.get("paths", []) if p["id"]==action), None)
    if path:
        return dict(title=title, choice="Путь: "+path["name"], category="path")
    return None

def chapter_choice(title, choices, action):
    selected = next((c for c in choices if c["id"] == action), None)
    return dict(title=title, choice=selected["label"], category="event") if selected else None

def rows_after(db, char, items):
    """The resolver already owns these item rows under lock."""
    from app.models.game import Item
    candidates = [*items, *(row for row in db.new if isinstance(row, Item) and row.owner_char_id==char.id)]
    result, seen = [], set()
    for row in candidates:
        key = str(row.id) if row.id is not None else id(row)
        if key in seen or row in db.deleted or getattr(sqlinspect(row, raiseerr=False), "deleted", False):
            continue
        seen.add(key)
        result.append(row)
    return result

def capture(char, state, items, *, hp=None):
    bag = {}
    for code, row in (state.get("bag") or {}).items():
        if isinstance(row, dict):
            bag[code] = (row.get("name") or code, row.get("qty", 0))
    inventory, gear = {}, {}
    counts = Counter()
    from app.domains.world.survival import materials
    for row in items:
        if not row.quantity or row.quantity<=0:
            continue
        code = row.template_code
        genetics = getattr(row,"genetics",None) or {}
        name = genetics.get("custom_name") or genetics.get("name") or materials.get(code,{}).get("name") or code
        counts[code] += row.quantity
        inventory[code] = (name, counts[code])
        # Some actual tools (the Mire torch, for example) are used from the
        # backpack. Measuring only equipped slots silently hides their wear.
        if row.id is not None and (row.max_durability or 0) > 0:
            gear[str(row.id)] = (name, row.durability, code)
    from app.domains.crafting.mastery import rules
    xp = {rules["names"][job]: (getattr(char,"skills",None) or {}).get("profession_"+job, {}).get("exp", 0)
          for job in rules["names"]}
    from app.core.config import settings
    if settings.enable_fate201:
        xp["Опыт героя"] = ((getattr(char,"skills",None) or {}).get("fate090") or {}).get("xp",0)
    weather = state.get("weather") or {}
    from app.domains.world import curse202
    global_curses = sorted(curse202.state(char)["curses"])
    return dict(hp=max(0, char.hp if hp is None else hp), stamina=char.stamina, gear=gear,
                inventory=inventory, bag=bag, xp=xp,
                heat=weather.get("heat"), globalCurses=global_curses,
                hazards={k:bool(state.get(k)) for k in ("sick", "bleed", "curse", "fever")},
                wounds=state.get("wounds") or 0)

def changes(before, after, *, omit_inventory_gains=False):
    result=[]
    def add(kind,name,a,b,code=None):
        if a==b:return
        result.append(dict(kind=kind,name=name,before=a,after=b,delta=b-a,**({"code":code} if code else {})))
    for kind,name in (("hp","Здоровье"),("stamina","Силы"),("heat","Тепло")):
        a,b = before.get(kind), after.get(kind)
        if a is not None and b is not None:
            add(kind,name,a,b)
    for kind,label in (("bag","Добыча"),("inventory","Рюкзак")):
        old,new=before[kind],after[kind]
        for code in sorted(old.keys() | new.keys()):
            name=(new.get(code) or old[code])[0]
            a,b=old.get(code,("",0))[1],new.get(code,("",0))[1]
            if kind=="inventory" and omit_inventory_gains and b>a:
                continue
            add(kind,name,a,b,code)
    for key in sorted(before["gear"].keys() & after["gear"].keys()):
        name,a,code=before["gear"][key]
        b=after["gear"][key][1]
        add("gear",name,a,b,code)
    for name in sorted(before["xp"].keys() & after["xp"].keys()):
        add("xp",name,before["xp"][name],after["xp"][name])
    for key,name in (("sick","Отравление"),("bleed","Кровотечение"),("curse","Проклятие"),("fever","Лихорадка")):
        add("status",name,int(before["hazards"][key]),int(after["hazards"][key]))
    # Persistent fate201 curse state, distinct from a short expedition hazard.
    from app.domains.world.fate200_catalog import CURSES
    previous=set(before.get("globalCurses", ())); current=set(after.get("globalCurses", ()))
    for code in sorted(previous ^ current):
        if code in CURSES:
            add("status","Проклятие: "+CURSES[code]["name"],int(code in previous),int(code in current),code)
    add("wounds","Раны",before["wounds"],after["wounds"])
    return result

def fallback_prose(deltas):
    """Older side-event outcomes have no authored text; describe observed facts only."""
    lines=[]
    def any_kind(kind,pred):
        return any(row["kind"]==kind and pred(row["delta"]) for row in deltas)
    if any_kind("bag",lambda n:n>0):lines.append("В походной сумке появилась добыча.")
    if any_kind("inventory",lambda n:n>0):lines.append("Найденное оказалось в рюкзаке.")
    if any_kind("hp",lambda n:n<0):lines.append("Не обошлось без ранения.")
    if any_kind("hp",lambda n:n>0):lines.append("Удалось восстановить здоровье.")
    if any_kind("status",lambda n:n>0):lines.append("Появилось опасное состояние.")
    if any_kind("bag",lambda n:n<0):lines.append("Часть походной добычи потеряна.")
    if any_kind("inventory",lambda n:n<0):lines.append("Израсходованы припасы.")
    if any_kind("gear",lambda n:n<0):lines.append("Снаряжение пострадало.")
    if any_kind("gear",lambda n:n>0):lines.append("Часть прочности снаряжения восстановлена.")
    if any_kind("xp",lambda n:n>0):lines.append("Действие дало практический опыт.")
    if not lines and any_kind("stamina",lambda n:n<0):lines.append("На это ушли силы.")
    return " ".join(lines) or "Удалось продолжить путь без дополнительных потерь и находок."

def create(revision, context, before, after, text="", *, scope="road", omit_inventory_gains=False):
    if not context:
        return None
    delta = changes(before,after,omit_inventory_gains=omit_inventory_gains)
    if context.get("category") == "path" and not text and not any(d["kind"]!="stamina" for d in delta):
        return None
    # Remove only legacy technical notice fragments paired with measured changes.
    # Authored paragraphs remain intact. A legacy notice may mix prose and numbers.
    text = (text or "").strip()
    if text == context.get("choice", "").strip():
        # A historical resolver may supply the pressed button. This is never
        # an observed outcome. Reuse measured consequences instead.
        text = ""
    if " · " in text or re.fullmatch(r"(?:Рана|Ранение|Здоровье|Силы|Утеряно|Потеряно сырья)\s*[+−-]?\s*\d+", text, re.IGNORECASE):
        parts=text.split(" · ")
        cleaned=[]
        i=0
        while i<len(parts):
            part=parts[i].strip()
            if part.casefold() in {"утеряно","потеряно сырья"} and i+1<len(parts) and parts[i+1].isdigit():
                i+=2;continue
            if re.fullmatch(r"(?:Рана|Ранение|Здоровье|Силы|Утеряно|Потеряно сырья)\s*[+−-]?\s*\d+",part,re.IGNORECASE):
                i+=1;continue
            if any(row["name"]==part.rsplit(" ",1)[0] and re.search(r"[+−-]\d+$",part) for row in delta):
                i+=1;continue
            cleaned.append(part)
            i+=1
        text=" ".join(cleaned)
        if text == context.get("choice", "").strip():
            text = ""
    # A bare legacy heading is not a description of what happened. Preserve the
    # real result, but turn the confirmed retreat into readable prose.
    if text == "Отступление":
        text = "Опасное место позади." + (" " + fallback_prose(delta) if delta else "")
    text = text or fallback_prose(delta)
    return dict(id=f"{scope}:{revision}", title=context["title"], choice=context["choice"],
                text=text, changes=delta,
                **({"eventId":context["eventId"]} if context.get("eventId") else {}))
