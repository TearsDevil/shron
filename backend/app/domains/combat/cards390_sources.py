"""Native UUID-pinned training build. Never mutate origin inventory."""
from app.models.game import Item,ItemCategory
from sqlalchemy import select
from app.domains.world import fate200,curse202,relic252
from app.domains.crafting import cudgel266,professions132
from app.domains.combat import cards389 as e,gear_062

BASE_UNARMED=["jab","jab","duck","jab"]

def source(i):
 catalog=fate200.equipment(); variant=catalog[1].get(fate200.variant(i),{}); recipe=catalog[0].get(i.template_code,{})
 name=(i.genetics or {}).get("custom_name") or variant.get("name") or recipe.get("name") or (gear_062.WEAPONS.get(i.template_code) or gear_062.ARMOR.get(i.template_code) or ("Предмет",))[0]
 return {"name":name,"uuid":str(i.id),"template":i.template_code,"durability":i.durability,"maxDurability":i.max_durability,
         "rarity":i.rarity.value,"quality":i.quality_score,"trait":cudgel266.trait_id(i) if cudgel266.exact(i) else None}

async def load(db,char):
 rows=(await db.scalars(select(Item).where(Item.owner_char_id==char.id,Item.hut_id==char.hut_id,Item.quantity>0).order_by(Item.id).with_for_update())).all()
 return list(rows)

def build(char,items):
 run=curse202.state(char)
 # Do not make a dormant/experimental relic grant a spell; base weapon shape
 # remains available only for non-relic ordinary equipment.
 worn=fate200.worn_items(char,run,items)
 weapon=next((i for i in worn if i.equipped_slot=="MAIN_HAND" and i.category==ItemCategory.WEAPON),None)
 family=fate200.family(weapon) if weapon else None
 weapon_cards={"short":e.deck((0,0,0))[:4],"blunt":e.deck((1,0,0))[:4],"long":e.deck((2,0,0))[:4],"staff":["knock","oak","club","aim"]}.get(family,BASE_UNARMED).copy()
 if weapon is None:weapon_cards=BASE_UNARMED.copy()
 shield=next((i for i in worn if i.equipped_slot=="OFF_HAND" and i.category==ItemCategory.ARMOR),None)
 armor=next((i for i in worn if i.equipped_slot=="BODY" and i.category==ItemCategory.ARMOR),None)
 defense=["ward","ward","rip"] if shield else ["parry","ward","counter"] if armor else ["duck","parry","knock"]
 skill=["counter","sidestep","counter"]
 # Native profession progression earns only one same-budget replacement.
 if professions132.rank(char,"hunter")>=professions132.FIELD_RANK:skill=["rush","counter","finish"]
 wrap=next((i for i in fate200.available_items(char,run,items) if i.template_code=="field_wrap" and i.category==ItemCategory.CONSUMABLE and not fate200.protected(i) and not i.equipped_slot),None)
 if wrap:skill[0]="band"
 meta={"weapon":source(weapon) if weapon else None,"shield":source(shield) if shield else None,"armor":source(armor) if armor else None,
       "wrap":source(wrap) if wrap else None,"magic":None}
 if weapon and not relic252.code_of(weapon):
    magic=fate200.ready_magic(char,run,items)
    if magic and not fate200.INCANTATIONS[magic].get("exclusive"):
        spec=fate200.INCANTATIONS[magic]
        kind="spell_force" if spec["benefit"] in ("force","break") else "spell_guard"
        # One training cast only; price and wear from genuine native quote;
        # card effect in this sandbox is deliberately provisional, not a native spell.
        from app.domains.combat.fate201_magic import effective_wear
        meta["magic"]={"code":magic,"name":spec["name"],"price":spec["price"],"hp":spec["hp"],
                       "stamina":spec["stamina"],"wear":effective_wear(weapon,run,spec,char=char,items=items)}
        weapon_cards[-1]=kind
 return weapon_cards+defense+skill,meta
