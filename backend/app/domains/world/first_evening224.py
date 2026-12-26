"""First evening admission and facts; extensions to native 030/edge/crafting.

No parallel character, wallet, quest engine or realm. Only a new tutorial
generation opts in at the first server-confirmed intro. Old saves drain their
exact historical path. This is deliberately not the 225 world graph.
"""
from copy import deepcopy
import time
from collections import Counter
from fastapi import HTTPException
from sqlalchemy import select
from app.core.config import settings
from app.models.game import Item, ItemCategory, CharacterStatus

KEY = "firstEvening224"
RECIPE = "knotted_cudgel"
INTRO = (
    {"id":"road","title":"Чёрный Мор","text":"Туман затянул лесную дорогу. Перед глазами потемнело; где-то за деревьями звенел колокол."},
    {"id":"rescue","title":"Чужая рука","text":"Последнее, что помню, — чьи-то шаги и руки, подхватившие меня у тропы. Потом скрипнул засов."},
    {"id":"wake","title":"Последний очаг","text":"Пахнуло дымом. Холод тянул из-под половиц. Чей-то голос позвал к огню. Я в схроне — и ещё живу."},
)


def marked(raw):
    value=(raw or {}).get(KEY)
    return isinstance(value,dict) and value.get("introSeen") is True


def initial_route(raw):
    from app.domains.world import progression222
    if progression222.active(raw or {}):
        return bool(progression222.lock(raw, progression222.ORDER[1]))
    return marked(raw) and int((raw or {}).get("road_count",0)) < 2


def offered(char):
    return marked(char.narrative) or (
        settings.enable_first_evening224 and not char.customization_completed and char.onboarding_step==0)


def activate(char, stamp):
    from app.domains.world import state223
    raw=dict(char.narrative or {})
    if not marked(raw):
        raw[KEY]={"introSeen":True}
        state223.reset_anchor(raw,stamp)
        char.narrative=raw


def outing_returned(raw):
    return marked(raw) and bool(raw[KEY].get("outingReturned"))


def mark_outing(raw):
    raw[KEY]={**raw[KEY],"outingReturned":True}


def record_craft(char, item_id):
    raw=dict(char.narrative or {})
    raw[KEY]={**raw[KEY],"craftedItemId":item_id}
    char.narrative=raw


def craft_id(raw):
    return (raw or {}).get(KEY,{}).get("craftedItemId") if marked(raw) else None


def active_tutorial(char):
    return marked(char.narrative) and char.onboarding_step < 5


async def settle_home(db, char, *, now=None):
    """New private tutorial has no shared heat or free invented time. A real
    home interval earns the existing cold rest rate, never while in the edge.
    Use the same native recovery and monotonic anchor as QA045.
    """
    from app.domains.world import survival,state223
    if not active_tutorial(char) or not char.customization_completed or char.status != CharacterStatus.IDLE:
        return False
    original=char.narrative or {}
    if original.get("edge"):
        return False
    raw=deepcopy(original)
    now=int(time.time()) if now is None else now
    if not isinstance(raw.get("rest"), int):
        state223.reset_anchor(raw,now)
    before=(char.hp,char.stamina,char.has_chill)
    survival.rest(char,raw,now)
    if raw != original:
        char.narrative=raw
    return raw!=original or before!=(char.hp,char.stamina,char.has_chill)


async def owned_rows(db,char):
    return list((await db.scalars(select(Item).where(Item.owner_char_id==char.id,Item.quantity>0))).all())


def inventory_view(rows):
    """The personal story bag now shows actual resources and the true crafted
    instance, not a second copy of the old illustrative weapon.
    """
    from app.core.game_data import game_data_manager
    data=game_data_manager.current
    counts=Counter()
    for row in rows:
        mat=data.get_material(row.template_code)
        name=(mat.name if mat else data.recipes_riddles.recipes[RECIPE].name if row.template_code==RECIPE
              else (row.genetics or {}).get("custom_name") or row.template_code)
        counts[name]+=row.quantity
    return dict(counts)


async def project_craft(db,char,rows=None):
    """Project exact actual personal inventory and existing recipe. No RNG."""
    from app.core.game_data import game_data_manager
    from app.domains.hut.service import serialize_item
    data=game_data_manager.current
    recipe=data.recipes_riddles.recipes[RECIPE]
    items=await owned_rows(db,char) if rows is None else rows
    qty=Counter()
    for i in items:
        if i.category==ItemCategory.RESOURCE and i.quantity>0:
            qty[i.template_code]+=i.quantity
    costs=Counter(code for code in (recipe.slots.base,recipe.slots.binding,recipe.slots.working_part) if code)
    materials=[dict(code=code,name=data.get_material(code).name,have=qty[code],need=need) for code,need in costs.items()]
    item=next((i for i in items if str(i.id)==craft_id(char.narrative) and i.template_code==RECIPE and i.quantity>0),None)
    return dict(recipe=RECIPE,name=recipe.name,materials=materials,
                ready=all(row["have"] >= row["need"] for row in materials),baseStats=dict(recipe.base_stats),
                baseDurability=recipe.base_durability,**({"craftedItem":serialize_item(item)} if item else {}))


def preserve_private(char):
    if offered(char) and char.onboarding_step < 5:
        raise HTTPException(409,"Сначала заверши обучение у Борислава")


def guarantee_gather(edge):
    """Actual chosen birch action only (same real stamina cost as native).
    At least one unit of each common recipe ingredient, not an additional
    rare roll or a free automatic return reward.
    """
    from app.core.game_data import game_data_manager
    materials={"dry_branch":1,"bast":1}
    if edge.get("purpose224")=="outing":
        materials["raw_firewood"]=2
    for code,need in materials.items():
        item=edge["bag"].get(code)
        if not item or item["qty"]<need:
            edge["bag"][code]=dict(name=game_data_manager.current.get_material(code).name,
                                    category="RESOURCE",qty=need)
    edge["gathered224"]=True
