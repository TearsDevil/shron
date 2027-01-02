"""Four distinct retained-hand ambient candidates. OFF by default.

No authored city/region battles, boss, hunting or group combat. Only exact
fresh ordinary expedition event on its actual region, using native settlement.
"""
import hashlib,json
from app.core.config import settings
from app.domains.world import tikhovodie268_region

FLAGS={
 'REG_045_DEAD_VILLAGE':'enable_card702_dead_village',
 'REG_045_DROWNED_MILL':'enable_card702_drowned_mill',
 'REG_045_SHATTERED_IDOL_SHRINE':'enable_card702_idol_shrine',
 'REG_268_TIKHOVODIE':'enable_card702_tikhovodie',
}
SPECS={
 'REG_045_DEAD_VILLAGE':('fast',3,'DV','Одичавшие псы',[
   'Засада',11,15,[['strike','strike','heavy'],['strike','brace','strike']],
   {'strike':'Псы мечутся у развалин','heavy':'Пёс припал к земле перед броском','brace':'Псы держатся за развалинами'}]),
 'REG_045_DROWNED_MILL':('ordinary',3,'DM','Водяные упыри',[
   'Засада',11,15,[['strike','brace','heavy'],['strike','heavy','brace']],
   {'strike':'Упырь поднимается из воды','heavy':'Упырь бросается с мокрых досок','brace':'Упырь уходит под настил'}]),
 'REG_045_SHATTERED_IDOL_SHRINE':('heavy',4,'SIS','Осквернённые стражи',[
   'Засада',14,18,[['brace','heavy','strike'],['heavy','strike','brace']],
   {'strike':'Страж шагнул из-под идола','heavy':'Страж поднимает руки для замаха','brace':'Страж смыкает плечи'}]),
 'REG_268_TIKHOVODIE':('magic',3,'TIKH','Тени под затворами',[
   'Засада',11,15,[['strike','brace','heavy'],['heavy','strike','brace']],
   {'strike':'Тень скользит вдоль затвора','heavy':'Тьма поднимается из-под воды','brace':'Тень прячется за затвором'}]),
}
ENEMY={key:(spec[0],6+4*spec[1]) for key,spec in SPECS.items()}

def enabled(region_id):
    return bool(region_id in FLAGS and settings.enable_card702_retained and getattr(settings,FLAGS[region_id]))

def allowed_prefix(region_id,prefix):
    if region_id==tikhovodie268_region.REGION:
        return ('EVT_268_TIKH_',)
    return ('EVT_045_'+prefix+'_','EVT_045_R1A_'+prefix+'_')

def city_admitted(raw,edge,region_id):
    if region_id!=tikhovodie268_region.REGION:return True
    from app.domains.world import tikhovodie268
    return tikhovodie268_region.admitted(raw,edge) and not tikhovodie268.active(raw,edge)

KEY='ambient702e'
VERSIONS={key:'702e-ambient-v1:'+hashlib.sha256(json.dumps(spec,ensure_ascii=False,separators=(',',':'),sort_keys=True).encode()).hexdigest()[:16] for key,spec in SPECS.items()}

def valid(pin):
    rid=pin.get('region')
    spec=SPECS.get(rid)
    return bool(spec and pin.get(KEY)==VERSIONS[rid] and pin.get('enemyName')==spec[3]
      and pin.get('encounter','').startswith(allowed_prefix(rid,spec[2]))
      and pin['battle'].get('enemyRules')==spec[4])
