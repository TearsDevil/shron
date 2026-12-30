"""Bounded authored contextual outcomes, independent of global difficulty.

Admission and atmosphere pinned per genuine attempt. No random draws, new
currencies or ending replacements. Effects share the original locked decision
transaction and receipt. Only specifically audited non-terminal choices.
"""
from app.core.config import settings
from app.models.game import ItemCategory
from app.domains.crafting import mastery, cudgel266
from app.domains.world import attributes203, curse202, felix212, pack261, weather130, wisdom266, injuries261

KEY = "context279"
PREP = ":rope279"
GOOSE = "ADV_275_GOOSE"
BATH = "ADV_275_BATH"
POST = "ADV_276_POST"
HONEY = "ADV_164_06_HONEY_APIARY"
DEVILS = "ADV_232_DEVILS236"
RULES = {
    (GOOSE,"S3","C3_2"), (GOOSE,"S4","C4_2"),
    (BATH,"S5","C5_4"),
    (POST,"S3","C3_1"), (POST,"S5","C5_2"),
    (HONEY,"S02","C02_B"),
    (DEVILS,"S30","C30_C"),
}
ROPE = (POST,"S3","C3_1")
STORIES = frozenset(x[0] for x in RULES)


def start(saved, story):
    # Never alter an already active pre-pilot story. Caller owns check fresh.
    saved.pop(KEY,None)
    if settings.enable_context279 and story["id"] in STORIES:
        saved[KEY] = {"v":1,"air":weather130.conditions().public(),"claims":[]}


def target(saved,story,scene,choice):
    mark=saved.get(KEY) or {}
    return (mark.get("v")==1 and not choice.get("ending_id") and choice.get("next_scene")
            and (story["id"],scene["id"],choice["id"]) in RULES)


def rope_available(saved,story,scene,choice,edge):
    return (target(saved,story,scene,choice) and (story["id"],scene["id"],choice["id"])==ROPE
            and (edge.get("stock261") or {}).get("rope261",0)>0)


def _working(items, slot, category):
    return next((i for i in items if i.equipped_slot==slot and i.category==category
                 and i.quantity>0 and i.durability>0),None)


def _skilled(char, profession):
    return ((getattr(char,"appearance",None) or {}).get("origin")==profession
            or mastery.level(mastery.experience(char,profession))>=2)


def _stat(char,name):
    return attributes203.excess(char,name)>=3


def evaluate(char,raw,edge,items,story,saved,scene,choice,*,prepared=False):
    """Return native extra effects and post-action prose. No mutation except
    in commit(), invoked after the ordinary native effects have succeeded."""
    if not target(saved,story,scene,choice):return None
    mark=saved[KEY]
    key=(story["id"],scene["id"],choice["id"])
    identity=scene["id"]+":"+choice["id"]
    if identity in mark["claims"]:return None
    air=mark["air"]
    wet=air.get("weather") in {"rain","storm"}
    dark=air.get("part")=="night"
    hurt=injuries261.present_codes(raw,edge,char)
    cursed=curse202.active_codes(char)
    effects=[]
    weapon=None
    notes=[]
    flags=set(saved.get("flags",()))
    def cost(amount):
        if amount>0:effects.append({"type":"stamina","delta":-min(5,amount)})
    if key==(GOOSE,"S3","C3_2"):
        weapon=_working(items,"MAIN_HAND",ItemCategory.WEAPON)
        if weapon is None or curse202.no_weapon(char):return None
        if cudgel266.enabled() and cudgel266.trait_id(weapon)=="voids":
            notes.append("Дубина отозвалась у пустоты под настилом; рычаг удалось поставить там, где доска подалась.")
        elif _skilled(char,"carpenter") or _stat(char,"intellect"):
            notes.append("Под поперечиной нашлась опора; доску удалось отжать, не выворачивая рукоять.")
        else:
            cost(1+int(wet))
            effects.append({"type":"gear_damage","slot":"MAIN_HAND","amount":1})
            notes.append("Рукоять заскрипела, рычаг пришлось переставить. Девочка всё равно оказалась у тебя на руках.")
    elif key==(GOOSE,"S4","C4_2"):
        if "FLAG_275_BELL" in flags:
            notes.append("Гусь сам зажал язычок бубенца клювом. На миг вода отхлынула; ты успел набрать воздуха, хотя до берега ещё далеко.")
        elif _stat(char,"strength") or _stat(char,"endurance"):
            notes.append("Упор плечом выдержал; мальчишке не пришлось снова тянуть сестру.")
        else:
            extra=2+int(wet)+int(bool(hurt) or "cold_blood" in cursed)
            cost(extra)
            notes.append("Девочка вылезла, но ты потерял опору и ещё раз вытягивал себя на руках.")
    elif key==(BATH,"S5","C5_4"):
        # This answer is already gated by the earlier witnessed sleep clue.
        # No new correct answer, and do not undo the original consequence.
        if "FLAG_275_SLEEP" not in flags:return None
        if _stat(char,"intellect") and "crooked_sight" not in cursed:
            notes.append("Ты вспомнил точные слова парня. У банника закончились возражения раньше, чем у тебя дыхание.")
        else:
            cost(2)
            notes.append("Пришлось дважды пересказать разговор у печи: стены перебивали, а ты наконец свёл сказанное воедино.")
    elif key==ROPE:
        boots=_working(items,"BOOTS",ItemCategory.ARMOR)
        strain=max(0,2+int(wet)+int(dark)+int(bool(hurt))-int(bool(boots))-int(_stat(char,"dexterity"))-int(_skilled(char,"hunter")))
        if prepared:
            if not any(i.template_code=="rope261" and i.quantity>0 and i.category==ItemCategory.CONSUMABLE and not i.equipped_slot
                       for i in pack261.items_available(edge,items)):
                raise ValueError("Верёвки больше нет в дорожных припасах")
            effects.append({"type":"medicine","code":"rope261"})
            strain=max(0,strain-3)
            notes.append("Ты закрепил страховочную верёвку; оставил её висеть на ветке, чтобы спуститься с мешком.")
        if strain:
            cost(strain)
            notes.append("Ветки не сразу выдержали вес. Пришлось подтянуться ещё раз, прежде чем мешок оказался в руках.")
        elif not prepared:
            notes.append("Удалось найти надёжный упор и снять мешок одним подъёмом.")
    elif key==(POST,"S5","C5_2"):
        if _skilled(char,"carpenter") or _stat(char,"intellect") or "FLAG_276_SEAL" in flags:
            notes.append("Засов оказался заклинен в перекошенной проушине. Ты перестал рвать ворота на себя и проверил петлю; теперь видно, куда уходят письма.")
        else:
            cost(2+int(wet))
            notes.append("Первый рывок ничего не дал; ты перенёс упор на другую ногу. Из-под перекладины выскользнули ещё обрывки.")
    elif key==(HONEY,"S02","C02_B"):
        # Contact with sticky sweet substance is an authored physical hazard.
        # Only an actual existing open wound can introduce the delayed poison,
        # not generic cold or missing armor. Existing antidote remains available.
        if edge.get("bleed") or raw.get("bleed") or "bleeding" in hurt:
            effects.append({"type":"delayed_poison","onset":1})
            notes.append("Липкая капля попала на свежую рану; защипало, а потом стало странно тепло.")
        else:
            notes.append("Липкая капля стекла мимо пальцев. Ты вытер руку о сухой край бумаги.")
    elif key==(DEVILS,"S30","C30_C"):
        relation=felix212.read(raw)
        if "felix" not in flags or relation["dead"]:return None
        if relation["betrayals"] and relation["trust"]<0:
            cost(3)
            notes.append("Феликс не забыл прежнего обмана. Пришлось самому задержать Кузьму, пока плут решался распахнуть суму.")
        elif relation["rescues"] or relation["trust"]>0:
            notes.append("Феликс поймал твой взгляд и отвлёк Кузьму без второго знака. Старый добрый поступок не забылся.")
        else:
            cost(1)
            notes.append("Феликс затянул миг, проверяя, что ты действительно уходишь вместе со всеми.")
    return {"identity":identity,"effects":effects,"prose":" ".join(notes),
            "weapon":weapon,"before":weapon.durability if weapon is not None else None}


def record_pry(char,story,result):
    # Item was in working condition when it actually served as a lever.
    # Award happens in the same transaction before native wear can break it.
    if result and (weapon:=result.get("weapon")):
        context=f"context279:{story['id']}:{result['identity']}"
        cudgel266.record_use(char,context,"Спасение у моста",item=weapon,category="rescue",location=story["region"],outcome="Поднята девочка")

def commit(char,raw,saved,story,result):
    if not result:return
    saved[KEY]["claims"].append(result["identity"])
    if weapon:=result.get("weapon"):
        # Story ID and scene, not retries or requests, own the biography.
        cudgel266.record_break(weapon,result["before"],weapon.durability,source="Рычаг у моста")
    wisdom266.mark(raw,"context279")
