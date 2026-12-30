"""Private accepted derivative art only after its exact observed stage/flags."""
from app.core.config import settings
P='/assets/art371-private/'
SCENES={
 ('ADV_364_FOREST','B364_START'):('birch_guard',()),
 ('ADV_364_FOREST','B364_DONE'):('wood_after_victory',('FLAG_364_FOREST_WIN',)),
 ('ADV_364_VILLAGE','V364_START'):('bowl_at_threshold',()),
 ('ADV_364_VILLAGE','V364_NAME'):('turned_bench',('FLAG_364_VILLAGE_NAME',)),
 ('ADV_364_MILL','M364_START'):('mill_interior',()),
 ('ADV_364_MILL','M364_HATCH'):('prisoner_under_floor',('FLAG_364_MILL_SAVED',)),
 ('ADV_364_MILL','M364_DONE'):('disclosed_mill_weighing',('FLAG_364_MILL_PUBLIC','FLAG_364_MILL_SAVED')),
 ('ADV_364_RIFT','E364_START'):('rift_chains',()),
 ('ADV_364_RIFT','E364_DONE'):('rift_people_rescued',('FLAG_364_RIFT_SAVED',)),
}
def current(story,stage,saved):
 if not settings.enable_art346:return None
 match=SCENES.get((story,stage))
 if not match or not set(match[1])<=set(saved.get('flags',())):return None
 return {'src':P+match[0]+'.webp','effects':[],'roadScene':True}
