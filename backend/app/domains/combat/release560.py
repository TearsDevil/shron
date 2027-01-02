"""Exact narrow 560 candidate adapter, old 0961 physical settlement only.
This projection deliberately leaves all canonical ready spells, unrepresented
gear and non-ambient encounters in the old engine. No other private admissions.
"""
import hashlib,json
from fastapi import HTTPException
from app.core.config import settings
from app.models.game import ItemCategory
from app.domains.world import mire063,fate200,curse202,pack261,balance275,relic252,injuries261
from app.domains.hut import orders252
from . import release702e, release702c, cards439, cards483, cards389 as engine, gear586, gear603, gear631, gear663
KEY='release560'
REGIONS={'REG_045_BLACKWOODS':('ordinary',10),'REG_045_ROTTEN_MIRE':('fast',14),
         'REG_045_STONE_MEZHA':('heavy',18),'REG_045_ROOT_RIFT':('magic',22)}
CONTRACT={'rules':'560-native-ambient-v1','reducer':cards483.VERSION,'regions':REGIONS,
          'authority':'road456 canonical native transaction; no separate debit','limits':[6,3],
          'supplies':'all available wraps must be represented; no other consumable',
          'safeMagic':'two existing paid cards only with 477/449/fate201 flags; otherwise classic',
          'fallback':['protected gear','unsupported weapon','spare wrap order','balance275','other supplies'],
          'preBattle':'existing ambush bypass only before first action','migrate':False}
VERSION=CONTRACT['rules']+':'+hashlib.sha256(json.dumps(CONTRACT,sort_keys=True).encode()).hexdigest()[:16]
SPECS={
 'REG_045_BLACKWOODS':('ordinary',1,'BW','Лесные упыри-следопыты',['Засада',5,8,[["strike","brace","heavy"],["strike","heavy","brace"]],{"strike":"Упырь крадётся из-за ствола","heavy":"Следопыт бросается вперёд","brace":"Тварь прикрывается корнями"}]),
 'REG_045_ROTTEN_MIRE':('fast',2,'RM','Болотный пиявочник',['Засада',8,12,[["strike","strike","heavy"],["strike","brace","strike"]],{"strike":"Пиявочник скользит вдоль кочки","heavy":"Тёмная спина выгнулась перед броском","brace":"Тварь ушла под воду"}]),
 'REG_045_STONE_MEZHA':('heavy',3,'SM','Каменный сторож',["Засада",11,15,[["brace","heavy","strike"],["heavy","strike","brace"]],{"strike":"Сторож движет каменной ладонью","heavy":"Каменное плечо поднимается для замаха","brace":"Сторож смыкает каменные плечи"}]),
 'REG_045_ROOT_RIFT':('magic',4,'RR','Порождение разлома',["Засада",14,18,[["strike","brace","heavy"],["heavy","strike","brace"]],{"strike":"Тень шевелится под корнями","heavy":"Из трещины поднимается тёмная волна","brace":"Порождение прячется в разломе"}])}
# Exact 483 generated role-card pools for accepted new states; never allow
# experimental memory, spell, group, training, or substituted deck sources.
ROLE_CODES={'weapon':{'c454_001','c454_002','c454_003','c454_021','c454_022','c454_026','c454_031','stab','c454_038','oak'},'body':{'jab','duck'},'shield':{'ward','c454_053'},'armor':{'parry'},'boots':{'c454_081'},'skill':{'c454_103','c454_101','duck'},'supply':{'band'}}

def scope(db):return mire063.binding_scope(db.get_bind().url)=='live'
def enabled(db):return settings.enable_card560_ambient and settings.enable_card663_release and scope(db)
def profile(char,rows,region=None):
 extension711=bool(region and region['id']=='REG_045_BLACKWOODS' and settings.enable_card702_retained and settings.enable_card711_spiked_club)
 q=gear663.profile(char,rows,extension711=extension711)
 return (q is not None,q)

def pinned_profile(pin,b,a):
 versions=(gear586,gear603,gear631,gear663)
 if pin.get(KEY)==VERSION:return not any(x.KEY in a for x in versions)
 if pin.get(KEY)==gear663.VERSION711:
  spec=SPECS['REG_045_BLACKWOODS']
  return pin.get('region')=='REG_045_BLACKWOODS' and pin.get('enemyName')==spec[3] and pin.get('encounter','').startswith(release702e.allowed_prefix('REG_045_BLACKWOODS',spec[2])) and b.get('enemyRules')==spec[4] and cards439.retained(b) and a.get(gear663.KEY,{}).get('contract')==gear663.VERSION711 and gear663.valid(b) and not any(x.KEY in a for x in versions if x is not gear663)
 return any(pin.get(KEY)==x.VERSION and (x is not gear663 or a.get(x.KEY,{}).get('contract')==gear663.VERSION) and x.valid(b) and not any(y.KEY in a for y in versions if y is not x) for x in versions)

def role_code(b,c,role,ref):
 mod=gear663 if gear663.active(b) else gear631
 if mod.active(b) and role in ('weapon','armor','shield') and b['sources'].get(role) and mod.condition(b,role)==0:
  return c==('jab' if role=='weapon' else 'duck') and ref==b['sources'][role]['uuid']
 if c in ROLE_CODES.get(role,set()):return True
 if role=='weapon' and c=='jab' and b.get('weaponWear')==0 and bool(b['sources'].get('weapon')) and ref==b['sources']['weapon']['uuid']:return True
 return bool(mod.active(b) and role in ('armor','shield') and c=='duck' and mod.condition(b,role)==0 and b['sources'].get(role) and ref==b['sources'][role]['uuid'])

def valid(pin):
 try:
  b=pin['battle']; a=b['six439']; expected=REGIONS.get(pin.get('region'))
  engine.validate(b)
  if cards439.HAND_KEY in a or cards439.HAND_KEY in pin:
   if not cards439.retained(b) or pin.get(cards439.HAND_KEY)!=cards439.HAND702:return False
  if expected is None and cards439.retained(b):
   expected=release702c.ENEMY.get(pin.get('region')) or (release702e.ENEMY.get(pin.get('region')) if release702e.valid(pin) else None)
  return bool(pinned_profile(pin,b,a) and expected and pin.get('road471') is True and not any(pin.get(k) for k in ('story471','wolfCard504','magic477','fateClock505','native545')) and not b.get('targets') and not b.get('magic') and b['version']==cards483.VERSION and (b['enemyKind'],b['enemyMax'])==expected and a.get('build')=='native' and a.get('road454') is True and not any(k in a for k in ('finite530','prototype500','reach514','memory489','memory457','memory515')) and len(b['cards'])==24==len(a['roles'])==len(a['refs']) and all(role_code(b,c,role,ref) for c,role,ref in zip(b['cards'],a['roles'],a['refs'])))
 except (KeyError,TypeError,AttributeError,AssertionError):return False

def drain(db,pin):return scope(db) and valid(pin)
def fresh(char,raw,edge):
 prior=(char.narrative or {}).get('edge') or {}
 return raw.get('edge') is edge and raw.get('revision')==(char.narrative or {}).get('revision') and bool(edge.get('encounter')) and not prior.get('foe') and not prior.get('encounter') and edge.get('visited')==[*prior.get('visited',[]),edge.get('encounter')] and edge['encounter'] not in prior.get('visited',[])
def spec_for(edge,region):
 from app.domains.world import expedition,cargo350,regional364
 from . import road431
 spec=SPECS.get(region['id']) or (release702c.SPECS.get(region['id']) if release702c.enabled() else None) or (release702e.SPECS.get(region['id']) if release702e.enabled(region['id']) else None);
 if not spec:return None
 kind,tier,prefix,name,rules=spec; ident=edge.get('encounter') or ''
 if region['tier']!=tier or edge.get('foe')!=6+4*tier or not ident.startswith(release702e.allowed_prefix(region['id'],prefix)) or expedition.events.get(ident,{}).get('region_id')!=region['id'] or edge.get('visited',[])[-1:]!=[ident] or any(k in edge for k in (cargo350.MARK,regional364.MARK,'wolf341',road431.KEY)):return None
 return spec

def eligible(char,raw,edge,items,region):
 if (region['id'] not in REGIONS and not (release702c.enabled() and region['id'] in release702c.ENEMY) and not release702e.enabled(region['id'])) or not release702e.city_admitted(raw,edge,region['id']) or not fresh(char,raw,edge) or edge.get(balance275.MARK) or orders252.ready(edge,'spare_wrap'):return False
 rows=pack261.items_available(edge,items)
 allowed,_=profile(char,rows,region)
 if not allowed:return False
 supplies=[i for i in rows if i.category==ItemCategory.CONSUMABLE and i.quantity>0]
 if len(supplies)>4 or any(i.template_code!='field_wrap' or i.quantity!=1 or not pack261.eligible(i) or fate200.protected(i) for i in supplies):return False
 if any(i.equipped_slot and (fate200.protected(i) or relic252.code_of(i)) for i in items):return False
 run=curse202.state(char)
 if any(i.equipped_slot=='MAIN_HAND' and i.quantity>0 and i.durability>0 and i.category!=ItemCategory.WEAPON for i in fate200.available_items(char,run,rows)):return False
 w=fate200.actual_weapon(char,run,rows)
 if w and fate200.family(w) not in ('short','blunt','long','staff'):return False
 # No experimental spell side effects or cooldown handling in A. Keep all existing active canonical incantations classic.
 if fate200.ready_magic(char,run,rows) or run.get('cooldowns'):return False
 return True

def deck_matches(char,edge,items,b):
 rows=pack261.items_available(edge,items);available={str(i.id) for i in rows if i.category==ItemCategory.CONSUMABLE and i.quantity>0}; a=b['six439'];refs={ref for ref,role in zip(a['refs'],a['roles']) if role=='supply'}
 return refs==available and not b.get('magic')
def before_action(b):return b['turn']==1 and b['played']==0 and b['six439']['redraws']==0 and b['six439']['slots']==3
def pre_battle(char,edge,pin):
 from app.domains.world import expedition
 if char is None or not valid(pin) or not before_action(pin['battle']):return []
 return [{**c,'id':'card431:evade:'+c['id'],'enabled':char.stamina>=c['staminaCost']} for c in expedition.ambush_choices122(char,edge)]
def verify(pin,stamina_before,stamina_after,expected,slots_before,action,b):
 if not valid(pin) or not 0<=stamina_after<=stamina_before or stamina_before-stamina_after!=expected:raise HTTPException(409,'Расход сил не совпал')
 a=b['six439'];slots=a['slots']
 if len(b['hand'])>cards439.hand_limit(b) or not 0<=slots<=3 or ((action.startswith('card431:play:') or action.startswith('card431:redraw:')) and slots!=slots_before-1):raise HTTPException(409,'Розыгрыш не совпал')
 return {'contract':pin[KEY],**({'rulesVersion':cards439.HAND702} if cards439.retained(b) else {}),'staminaQuoted':expected,'staminaActual':stamina_before-stamina_after,'slotsBefore':slots_before,'slotsAfter':slots}
def admit(db,char,raw,edge,items,region):
 from app.domains.world import wisdom266
 from . import road431
 if not(enabled(db) and char.hp>0 and eligible(char,raw,edge,items,region)):return False
 if not (spec:=spec_for(edge,region)):return False
 kind,_,_,name,rules=spec;rows=pack261.items_available(edge,items)
 allowed,quality=profile(char,rows,region)
 if not allowed:return False
 b=cards483.start(char,rows,road431.secrets.randbits(32),size=24,retain=False,enemy=kind,enemy_hp=edge['foe'],enemy_rules=rules,road=True,magic=False,hand_rules=cards439.HAND702 if settings.enable_card702_retained else None)
 if b['version']!=cards483.VERSION or not deck_matches(char,edge,items,b):return False
 a=b['six439'];supplies=set()
 for code,role,ref in zip(b['cards'],a['roles'],a['refs']):
  if role=='supply':
   row=next((x for x in rows if str(x.id)==ref),None)
   if row is None or ref in supplies or row.template_code!='field_wrap' or row.equipped_slot or row.quantity!=1 or fate200.protected(row):return False
   supplies.add(ref)
   if quality and quality['contract'] in (gear663.VERSION,gear663.VERSION711):
    q=gear663.quote_wrap(row,raw,region['id'])
    if q is None:return False
    k=str(next(i for i,r in enumerate(a['refs']) if r==ref and a['roles'][i]=='supply'))
    quality['supplyQuotes'][k]=q;a['heals'][k]=q['amount']
 b.update(hp=char.hp,maxHp=char.max_hp);a['ashThirst456']='ash_thirst' in curse202.active_codes(char);a['healAllowed456']=bool(edge.get('bleed') or injuries261.can_treat(raw,edge,'field_wrap',char))
 if quality is not None:a[{gear663.VERSION:gear663.KEY,gear663.VERSION711:gear663.KEY,gear631.VERSION:gear631.KEY,gear603.VERSION:gear603.KEY,gear586.VERSION:gear586.KEY}[quality['contract']]]=quality
 pin={'battle':b,'encounter':edge['encounter'],'region':region['id'],'hp':char.hp,'stamina':char.stamina,'gearPin':road431.gear_pin(items),'road471':True,'enemyName':name,'magic477':False,KEY:quality['contract'] if quality is not None else VERSION}
 if cards439.retained(b):pin[cards439.HAND_KEY]=cards439.HAND702
 if region['id'] in release702e.VERSIONS:pin[release702e.KEY]=release702e.VERSIONS[region['id']]
 if not valid(pin):return False
 wisdom266.mark(raw,'card_road702' if cards439.retained(b) else 'card_road456','card_road471','card_face497','card_contact483')
 if quality is not None:wisdom266.mark(raw,{gear663.VERSION:'card_quality663',gear663.VERSION711:'card_quality663',gear631.VERSION:'card_quality631',gear603.VERSION:'card_quality603',gear586.VERSION:'card_quality586'}[quality['contract']])
 edge[road431.KEY]=pin
 return True
