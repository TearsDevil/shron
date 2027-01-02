"""P4A live admission: precisely two reviewed complete equipped shapes.

This is independent of the earlier single-cudgel P4 live contract and the
local P4A experiment. No item is stripped from the hero. Every accessory
remains in the authoritative native loadout and an exact pinned UUID quote.
Only server-admitted P4AL sessions may drain on live, even after flag OFF.
"""
from fastapi import HTTPException
from app.core.config import settings
from app.domains.world import mire063, curse202, fate200
from app.models.game import ItemRarity, ItemCategory
from . import gear631, gear663, gear_062, wear222, supplies_062, traits169
from . import mire_p4_accessory as accessory

KEY="cardMire714"
MARKER="liveRelease714P4A"
COHORT="canonical-current-two-accessory-shapes-v1"
ENEMY="bog_wraith"
SHAPES={
    "belt-back-v1": {
        "MAIN_HAND":("knotted_cudgel","COMMON"),
        "BELT":("smith_hammer","COMMON"),"BACK":("rawhide_satchel","COMMON")},
    "belt-fine-body-neck-torch-v1": {
        "MAIN_HAND":("knotted_cudgel","COMMON"),
        "BELT":("smith_hammer","COMMON"),"BODY":("hide_coat","FINE"),
        "NECK":("bark_sign","COMMON"),"OFF_HAND":("hearth_torch","COMMON")},
}


def version():
    from . import mire_card714
    v=getattr(mire_card714,"VERSION4AL",None)
    return v if isinstance(v,str) and v.startswith("714-mire-bog-wraith-live-p4-accessory-v1:") else None


def _dependencies(url):
    from . import mire_release714 as base
    return version() is not None and base._dependencies(url)


def ready(url):
    enabled=bool(settings.enable_card714_mire_v4_accessory_live)
    if enabled and not _dependencies(url):
        raise HTTPException(503,"Допуск экипировки карточного Болотника P4A не готов")
    return {"mire_card714_p4a_live":enabled and _dependencies(url),
            "mire_card714_p4a_version":version() or "unavailable",
            "mire_card714_p4a_cohort":COHORT if enabled else "off",
            "mire_card714_p4a_resume_supported":version() is not None and mire063.binding_scope(url)=="live"}


def shape_id(complete):
    return next((k for k,v in SHAPES.items() if complete==v),None)


def fresh_live(url,char,s,items):
    if not(settings.enable_card714_mire_v4_accessory_live and _dependencies(url)):
        return False
    if (not isinstance(s,dict) or KEY in s or s.get("status")!="combat" or s.get("atHut",True)
            or s.get("episode")!="backwater" or s.get("activeEnemy")!=ENEMY or ENEMY in (s.get("defeated") or [])):
        return False
    old=s.get("battle") or {}
    if (old.get("status")!="active" or old.get("round")!=1 or old.get("revision")!=1
            or old.get("enemyProfile")!=ENEMY or old.get("rules")!=62 or wear222.KEY not in old
            or not gear_062.is_versioned(old.get("loadout",{}))):
        return False
    try:
        run=curse202.state(char)
        if (curse202.active_codes(char) or run.get("cooldowns") or fate200.ready_magic(char,run,items)
                or (char.narrative or {}).get("_coopBattle157")):
            return False
        worn=[i for i in items if i.quantity>0 and i.equipped_slot]
        if len({i.equipped_slot for i in worn})!=len(worn):
            return False
        shape=shape_id({i.equipped_slot:(i.template_code,i.rarity.value) for i in worn})
        if not shape:return False
        pins={};native_rows={}
        for row in worn:
            if (row.owner_char_id!=char.id or row.quantity!=1 or row.durability<=0
                    or traits169.item_code(row) or fate200.protected(row) or fate200.incantation(row)):
                return False
            if row.template_code in accessory.TEMPLATES:
                q=accessory.quote(row)
                if not q:return False
                pins[row.equipped_slot]=q
            else:
                # Exact native canonical gear quote (reject active histories,
                # spell/trait source, incompatible stats/materials/grade).
                q=gear631.quote(row)
                if not q:return False
            if row.category==ItemCategory.ARMOR:native_rows[row.equipped_slot]=str(row.id)
            elif row.category==ItemCategory.WEAPON:native_rows["weapon"]=str(row.id)
        if native_rows!=s.get("gearRows") or not accessory.native_shape(old,pins):
            return False
        # The complete native shell must retain all actual passive armor pieces;
        # no extra/missing slot may hide behind a correct accessory quotation.
        if set(p["slot"] for p in old["loadout"]["armor"])!=set(native_rows)-{"weapon"}:
            return False
        if (old["loadout"].get("weapon") or {}).get("code")!="knotted_cudgel":return False
        selected=old.get("selectedSupplies",{})
        if not isinstance(selected,dict) or len(selected)>1:return False
        if selected:
            key,qty=next(iter(selected.items()))
            i=next((x for x in items if str(x.id)==key),None)
            if (type(qty) is not int or qty!=1 or i is None or i.owner_char_id!=char.id
                    or not supplies_062.candidate(i) or i.template_code!="field_wrap"
                    or i.quantity!=1 or i.equipped_slot or fate200.protected(i)):return False
        return True
    except (AttributeError,KeyError,TypeError,ValueError):
        return False


def pinned_shape(pin):
    """Trust immutable source quotes, not current wear or fresh-admission flag."""
    try:
        if pin.get("version")!=version() or pin.get("enemy")!=ENEMY or not accessory.valid(pin):
            return None
        b=pin["battle"];profile=b["six439"][gear663.KEY];rows=profile["rows"]
        if (set(rows) not in ({"weapon"},{"weapon","armor"}) or len(profile["supplyQuotes"])>1
                or pin.get("magic714") is not None or pin.get("knotGuard714") is not False
                or b.get("magic") or (b.get("sources") or {}).get("magic")):
            return None
        w=rows["weapon"]
        if w["uuid"]!=pin["weaponUUID"] or type(w["plain"]) is not bool:return None
        complete={"MAIN_HAND":(w["template"],w["rarity"])}
        if "armor" in rows:
            q=rows["armor"];complete["BODY"]=(q["template"],q["rarity"])
        for slot,q in pin["accessories714"].items():
            if slot in complete:return None
            complete[slot]=(q["template"],q["rarity"])
        return shape_id(complete)
    except (AttributeError,KeyError,TypeError,ValueError):
        return None


def marker(pin):
    shape=pinned_shape(pin)
    return {"scope":"live","cohort":COHORT,"shape":shape,"version":pin["version"]} if shape else None


def tag_live(pin):
    from . import mire_release714 as base
    tag=marker(pin)
    if not tag or MARKER in pin or base.MARKER in pin:return False
    pin[MARKER]=tag
    return True


def can_resume(url,s):
    from . import mire_release714 as base
    if mire063.binding_scope(url)!="live":return False
    try:
        p=s[KEY];old=s["battle"];tag=marker(p)
        return bool(
            tag and base.MARKER not in p and p.get(MARKER)==tag
            and s["status"]=="combat" and s["atHut"] is False and s["episode"]=="backwater"
            and s["activeEnemy"]==ENEMY and ENEMY not in s["defeated"]
            and p["attempt"]==s["attempt"] and p["revision"]==s["revision"]
            and old["enemyProfile"]==ENEMY and old["rules"]==62 and old["status"]=="active"
        )
    except (AttributeError,KeyError,TypeError,ValueError):return False
