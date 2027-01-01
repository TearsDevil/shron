"""Conservative release admission guard; no new combat coefficients or effects.

Only plain COMMON canonical role stats are within the limited 483 evidence.
Actual modified gear/traits/magic retain classic, never delete an item, alter
its quality or convert an already-pinned battle. History without a property
is not an effect. This is intentionally a very restrictive release gate.
"""
from app.core.game_data import game_data_manager
from app.models.game import ItemCategory,ItemRarity
from app.domains.world import fate200,curse202
from app.domains.crafting import mastery,cudgel266

ROLES={'MAIN_HAND':ItemCategory.WEAPON,'BODY':ItemCategory.ARMOR}
TESTED={'MAIN_HAND':{'knotted_cudgel','hunter_spear','iron_cleaver','ember_brand'},'BODY':{'hide_coat'}}

def reason(char,items):
 cfg=game_data_manager.current
 run=curse202.state(char)
 # Classic and card readers do not agree on which row wins a damaged save's
 # duplicate slot. Never choose on behalf of the player.
 worn=[i for i in curse202.suppress_weapon(char,fate200.available_items(char,run,items)) if i.equipped_slot and i.durability>0]
 slots=[i.equipped_slot for i in worn]
 if len(set(slots))!=len(slots):return 'duplicate_slot'
 common=cfg.balance.crafting.rarity_tiers['COMMON']
 for i in worn:
  recipe=cfg.recipes_riddles.recipes.get(i.template_code);g=i.genetics or {};slot=i.equipped_slot
  if fate200.protected(i) or fate200.variant(i)!=i.template_code or recipe is None or ROLES.get(slot)!=i.category or recipe.category!=i.category.value or recipe.equipped_slot!=slot or i.template_code not in TESTED.get(slot,()):return 'unsupported_role_or_variant'
  if slot=='OFF_HAND' and not recipe.base_stats.get('block_chance_pct',0):return 'unsupported_shield'
  if i.rarity!=ItemRarity.COMMON or not common.min_q<=i.quality_score<=common.max_q:return 'rarity_or_quality'
  if g.get('active_skill') or fate200.incantation(i):return 'active_magic'
  # A contains no private memory443 service; inspect only known historical marker and fail closed on malformed data.
  carried=g.get(cudgel266.META,{})
  if not isinstance(carried,dict):return 'earned_property'
  history=carried.get('journey443',{})
  if not isinstance(history,dict) or history.get('discovered') or cudgel266.named(i):return 'earned_property'
  if g.get('perks'):return 'inherited_perk'
  if mastery.stats(i)!=dict(recipe.base_stats):return 'noncanonical_stats'
 return None

def compatible(char,items):return reason(char,items) is None
