"""Opt-in private pilot. Explicit authored decision hazards, no new wallet or HP system.

Pure evaluation; apply returned *native* effects inside existing choice transaction.
The same semantic decision has the same die even after retries/reconnect.
"""
from app.core.config import settings
from app.domains.crafting import mastery
from app.domains.world import fate199, fate201, curse202
from app.models.game import ItemCategory

KEY = "difficulty260"
AIR = "difficultyAir260"
PREP = ":prep260"
# (stat, DC, relevant equipment tag, profession, risk, prose for a costly success)
# Only nonterminal existing choices, reviewed against actual result prose.
# A fail adds plausible AFTERMATH; it never invalidates an author's puzzle flag,
# rewrites their ending, or invents a failed NPC rescue.
RULES = {
    ("ADV_164_01_EXTRA_SEAT","S03","C03_A"): ("strength",14,"EQUIP_TOOL","carpenter","strain","Под доской пришлось упереться плечом в камень."),
    ("ADV_164_01_EXTRA_SEAT","S04","C04_A"): ("charisma",13,None,None,"fear","До самой двери не отпускало ожидание удара."),
    ("ADV_164_01_EXTRA_SEAT","S06","C06_C"): ("endurance",15,"EQUIP_ARMOR","hunter","strain","Земля осыпалась под ногами, пришлось протискиваться следом."),
    ("ADV_164_02_NAMING_WELL","S02","C02_A"): ("will",14,"EQUIP_WARD",None,"fear","Чужие имена звенели в голове даже после ответа."),
    ("ADV_164_02_NAMING_WELL","S03","C03_B"): ("dexterity",14,"EQUIP_TOOL","carpenter","strain","Мокрая ось качнулась, мох заскользил под ногами."),
    ("ADV_164_03_LIVING_FUNERAL","S04","C04_B"): ("strength",15,"EQUIP_WEAPON",None,"strain","На перекрёсток пришлось тащить обмякшего приказчика."),
    ("ADV_164_03_LIVING_FUNERAL","S06","C06_A"): ("endurance",16,"EQUIP_ARMOR",None,"strain","Каждый шаг с раненым давался тяжелее предыдущего."),
    ("ADV_164_05_LAST_FIRE","S07","C07_B"): ("dexterity",16,"EQUIP_ARMOR","hunter","strain","Под льдом ещё долго хрустели чужие пальцы; пришлось бежать без передышки."),
    ("ADV_164_06_HONEY_APIARY","S03","C03_C"): ("dexterity",14,"EQUIP_ARMOR","herbalist","strain","Гудение придвинулось к рукавам; рамку пришлось держать на весу."),
    ("ADV_164_06_HONEY_APIARY","S05","C05_B"): ("will",15,"EQUIP_WARD",None,"fear","Одинаковые шаги вымотали сильнее обычного бега."),
    ("ADV_164_07_DEAD_DOUBLE","S04","C04_A"): ("strength",14,"EQUIP_TOOL","carpenter","strain","Влажная земля цеплялась за инструмент."),
    ("ADV_164_07_DEAD_DOUBLE","S03","C03_C"): ("charisma",14,"EQUIP_LIGHT_SOURCE",None,"fear","Чужой шёпот заставил старика отшатнуться."),
    ("ADV_164_08_GALLOWS_HOARD","S03","C03_B"): ("intellect",14,"EQUIP_TOOL","hunter","strain","Корни пришлось раздвигать на коленях."),
    ("ADV_164_09_FLOUR","S03","C03_A"): ("dexterity",15,"EQUIP_TOOL","carpenter","strain","Мокрый багор едва не выскользнул из рук."),
    ("ADV_164_09_FLOUR","S05","C05_B"): ("strength",16,"EQUIP_TOOL","carpenter","strain","Пока доска поддавалась, вода била по ногам."),
    ("ADV_164_10_REEDS","S04","C04_B"): ("endurance",14,"EQUIP_ARMOR","hunter","strain","Натянутая снасть больно потянула за руки."),
    ("ADV_164_10_REEDS","S05","C05_B"): ("strength",15,"EQUIP_TOOL","hunter","strain","Жердь согнулась под тяжестью лодки."),
    ("ADV_164_11_AXE","S04","C04_A"): ("strength",14,"EQUIP_TOOL","carpenter","strain","Сырой пень тяжело перевалился через корень."),
    ("ADV_164_12_ECHO","S02","C02_A"): ("intellect",15,"EQUIP_TOOL","carpenter","strain","Пришлось придерживать натянутый механизм, пока барабаны расходились."),
    ("ADV_164_12_ECHO","S05","C05_B"): ("endurance",15,"EQUIP_TOOL","hunter","strain","Канат натянулся, а камень всё ещё полз."),
}
STORIES = frozenset(key[0] for key in RULES)


def admits(story):
    # No new admission with absent/short secret. No fallback from an insecure default.
    return settings.enable_difficulty260 and len(settings.fate201_secret.encode()) >= 32 and story["id"] in STORIES


def stable_d20(secret,*identity):
    key=secret.encode() if isinstance(secret,str) else secret
    if len(key)<32:raise ValueError("difficulty260 secret too short")
    return 1+fate199.stable_number(key,"difficulty260",*identity)%20


def snapshot_air(saved):
    from app.domains.world import weather130
    saved[AIR] = weather130.conditions().public()


def preparation_available(saved,story,scene,choice,edge):
    rule=RULES.get((story["id"],scene["id"],choice["id"]))
    return bool(saved.get(KEY)==1 and rule and rule[4]=="strain" and edge.get("tonic260",0)>0
                and not edge.get("buffyHut245") and len(settings.fate201_secret.encode())>=32)


def evaluate(char,raw,edge,items,story,saved,scene,choice,*,secret=None,prepared=False):
    if saved.get(KEY) != 1 or edge.get("buffyHut245"):
        return None
    rule=RULES.get((story["id"],scene["id"],choice["id"]))
    if rule is None or choice.get("ending_id") or not choice.get("next_scene"):
        return None
    # Secret stays private and is not projected by present()/chronicle().
    key=(settings.fate201_secret if secret is None else secret).encode()
    if len(key)<32:
        return None # preserve ability to leave/finish if operator has removed secret
    stat,dc,gear,job,risk,prose=rule
    try:
        p=fate201.profile(char)
        val=fate199.BASE+p["allocated"][stat]
        val=curse202.effective_stat(stat,val,curse202.active_codes(char))
    except (fate199.RuleError, KeyError, AttributeError, TypeError):
        val=fate199.BASE
    score=max(-2,min(5,(val-fate199.BASE)//3))
    if gear in edge.get("adventureGear164",()):
        score+=2
    if job:
        origin=(getattr(char,"appearance",None) or {}).get("origin")
        rank=mastery.level(mastery.experience(char,job))
        score+=min(2,max(int(origin==job),rank//2))
    air=saved.get(AIR,{})
    if risk=="strain":
        dc+=int(air.get("weather") in ("rain","storm")) + int(air.get("part")=="night")
    luck=fate199.sealed_luck(key,char.id)
    roll=stable_d20(key,char.id,story["id"],saved.get("firstSeenAt",0),saved.get("retries227",0),len(saved.get("decisions",())),scene["id"],choice["id"])
    tonic=prepared and risk=="strain" and any(i.category==ItemCategory.CONSUMABLE and i.template_code=="tonic" and i.quantity>0 and not i.equipped_slot for i in items)
    effects=[{"type":"medicine","code":"tonic"}] if tonic else []
    tonic_note="Выпит приготовленный отвар. " if tonic else ""
    margin=roll+score+luck-dc+(4 if tonic else 0)
    if roll==20:
        return {"tier":"critical_success","effects":effects,"prose":tonic_note+"Необычная удача: тяжёлое дело обошлось без лишних потерь."}
    if roll!=1 and margin>=0:
        return {"tier":"success","effects":effects,"prose":tonic_note.strip()}
    if roll!=1 and margin>=-3:
        return {"tier":"partial","effects":effects+[{"type":"stamina","delta":-3}],"prose":tonic_note+prose+" Ушло больше сил, чем ожидалось."}
    critical=roll==1
    effects.append({"type":"stamina","delta":-6 if critical else -4})
    note=tonic_note+prose
    if risk=="strain":
        if not tonic or critical:
            effects.append({"type":"injury","severity":"medium" if critical else "minor"})
            note+=" Не обошлось без ранения."
    else:
        note+=" Страх и напряжение отняли силы."
    return {"tier":"critical_failure" if critical else "failure","effects":effects,"prose":note}
