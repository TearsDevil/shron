"""P4 release admission, separate from the experimental Mire reducer.

A trusted server-created live P4 pin has its own immutable provenance marker.
Local P1/P2/P3/P4 pins are never promoted to live. OFF stops fresh admissions
only: the same compatible code must continue authorized live P4 pins until
players finish/retreat normally. No actor or saved state is changed here.
"""
from fastapi import HTTPException
from app.core.config import settings
from app.domains.world import mire063, curse202, fate200
from app.models.game import ItemCategory, ItemRarity
from . import gear631, gear663, gear_062, wear222, supplies_062

KEY = "cardMire714"
MARKER = "liveRelease714P4"
COHORT = "common-canonical-knotted-cudgel-wrap0or1-v2"
ENEMY = "bog_wraith"


def _native_version():
    from . import mire_card714
    version=getattr(mire_card714,"VERSION4",None)
    return version if isinstance(version,str) and version.startswith("714-mire-bog-wraith-local-p4-v1:") else None


def _dependencies(url) -> bool:
    return bool(
        _native_version() is not None and mire063.binding_scope(url) == "live"
        and settings.enable_mire063_live and settings.mire063_mode == "on"
        and settings.enable_card702_retained and settings.enable_card663_release
        and settings.enable_gear160 and settings.enable_combat_062_inventory
        and settings.enable_wear222 and settings.five_sparks153_enabled
        and settings.enable_fate201 and settings.enable_decision_memory196 and settings.enable_wisdom266
    )


def ready(url) -> dict:
    """Validate only an explicitly requested release, never block flag-OFF drain.

    Laboratory flags do not influence production admission. Reject contradictory
    requested live admission instead of silently reporting enabled in /health.
    """
    enabled = bool(settings.enable_card714_mire_v4_live)
    if enabled and not _dependencies(url):
        raise HTTPException(503, "Допуск карточного Болотника P4 не готов")
    from . import mire_release714_accessory as live_accessory
    return {"mire_card714_p4_live": enabled and _dependencies(url),
            "mire_card714_p4_cohort": COHORT if enabled else "off",
            "mire_card714_p4_version": _native_version() or "unavailable",
            "mire_card714_p4_resume_supported": _native_version() is not None and mire063.binding_scope(url) == "live",
            **live_accessory.ready(url)}


def fresh_live(url, char, s, items) -> bool:
    """Strictly newly starting canonical cohort; no experimental promotion.

    Candidate release cohort accepts legacy plain or actual canonical crafted
    COMMON cudgel quotations, but remains smaller than P4 local coverage.
    Every additional build/spell/curse needs independent evidence and a new
    reviewed release cohort; this function is not an assertion of that evidence.
    """
    if not (settings.enable_card714_mire_v4_live and _dependencies(url)):
        return False
    if not isinstance(s, dict) or KEY in s or s.get("status")!="combat" or s.get("atHut", True):
        return False
    if s.get("episode")!="backwater" or s.get("activeEnemy")!=ENEMY or ENEMY in (s.get("defeated") or []):
        return False
    old = s.get("battle") or {}
    if (old.get("status")!="active" or old.get("round")!=1 or old.get("revision")!=1
            or old.get("enemyProfile")!=ENEMY or old.get("rules")!=62
            or wear222.KEY not in old or not gear_062.is_versioned(old.get("loadout",{}))):
        return False
    try:
        run = curse202.state(char)
        if (curse202.active_codes(char) or run.get("cooldowns") or fate200.ready_magic(char,run,items)
                or (char.narrative or {}).get("_coopBattle157")):
            return False
        worn = [i for i in items if i.quantity>0 and i.equipped_slot]
        if len(worn)!=1:
            return False
        w = worn[0]
        if (w.owner_char_id!=char.id or w.template_code!="knotted_cudgel"
                or w.category!=ItemCategory.WEAPON or w.equipped_slot!="MAIN_HAND"
                or w.rarity!=ItemRarity.COMMON or w.durability<=0):
            return False
        q=gear631.quote(w)
        if not q or q["rarity"]!="COMMON":
            return False
        if (s.get("gearRows") or {}).get("weapon")!=str(w.id):
            return False
        selected=old.get("selectedSupplies",{})
        if not isinstance(selected,dict) or len(selected)>1:
            return False
        if selected:
            key,qty=next(iter(selected.items()))
            item=next((i for i in items if str(i.id)==key),None)
            if (type(qty) is not int or qty!=1 or item is None or item.owner_char_id!=char.id
                    or not supplies_062.candidate(item) or item.template_code!="field_wrap"
                    or item.quantity!=1 or item.equipped_slot or fate200.protected(item)):
                return False
        return True
    except (AttributeError, KeyError, TypeError, ValueError):
        return False


def _v4(pin):
    # Lazy import: reducer owns the immutable P4 contract/version.
    version=_native_version()
    return version is not None and isinstance(pin,dict) and pin.get("version")==version


def _pinned_cohort(pin):
    """Validate actual saved source quotes, without recalculating worn gear.

    A broken weapon, spent wrap or changed flag must not strand a valid pin.
    The reducer independently enforces its exact current UUID/condition/receipt.
    """
    try:
        b=pin["battle"];q=b["six439"][gear663.KEY];rows=q["rows"]
        w=rows["weapon"]
        return bool(
            pin.get("enemy")==ENEMY and set(rows)=={"weapon"}
            and w["template"]=="knotted_cudgel" and w["rarity"]=="COMMON" and type(w["plain"]) is bool
            and w["uuid"]==pin["weaponUUID"]
            and len(q["supplyQuotes"])<=1 and pin.get("magic714") is None
            and pin.get("knotGuard714",False) is False and not b.get("magic")
            and not (b.get("sources") or {}).get("magic")
        )
    except (AttributeError,KeyError,TypeError,ValueError):
        return False


def marker(pin):
    return {"scope":"live","cohort":COHORT,"version":pin["version"]}


def tag_live(pin):
    """Only called after true fresh_live and native validation, before commit."""
    if MARKER in pin or not _v4(pin) or not _pinned_cohort(pin):
        return False
    pin[MARKER]=marker(pin)
    return True


def can_resume(url, s) -> bool:
    """Separate authorized drain from new admission; never mutates the pin."""
    scope=mire063.binding_scope(url)
    if not isinstance(s,dict) or KEY not in s:
        return False
    p=s[KEY]
    from . import mire_release714_accessory as live_accessory
    if not isinstance(p,dict):
        return False
    if scope=="isolated":
        # The original local contract still recovers local laboratory pins.
        # A copy of actual live provenance must not be acted on in local mode.
        return MARKER not in p and live_accessory.MARKER not in p and p.get("version")!=live_accessory.version()
    if live_accessory.MARKER in p or p.get("version")==live_accessory.version():
        return live_accessory.can_resume(url,s)
    if scope!="live" or not _v4(p) or not _pinned_cohort(p):
        return False
    try:
        old=s["battle"]
        return bool(
            p.get(MARKER)==marker(p)
            and s["status"]=="combat" and s["atHut"] is False
            and s["episode"]=="backwater" and s["activeEnemy"]==ENEMY
            and ENEMY not in s["defeated"]
            and p["attempt"]==s["attempt"] and p["revision"]==s["revision"]
            and old["enemyProfile"]==ENEMY and old["rules"]==62 and old["status"]=="active"
        )
    except (AttributeError,KeyError,TypeError,ValueError):
        return False
