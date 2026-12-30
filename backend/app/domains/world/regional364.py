"""Regional and later raid threats use the native 045 combat, never a choice of result."""
from app.core.config import settings
MARK='regional364Battle'
STATE='roadStories164'
THREATS={
 "R366_STORE.2":("ADV_366_RAID","R366_STORE","R366_WON","Охранник соляного сарая",36,("FLAG_366_FIGHT_WON",)),
 'B364_START.1':('ADV_364_FOREST','B364_START','B364_DONE','Берестяной сторож',24,('FLAG_364_FOREST_WIN',)),
 'V364_NAME.2':('ADV_364_VILLAGE','V364_NAME','V364_DONE','Тень у ограды',26,('FLAG_364_VILLAGE_WIN',)),
 'M364_START.1':('ADV_364_MILL','M364_START','M364_HATCH','Охранник мельницы',32,('FLAG_364_MILL_WIN','FLAG_364_MILL_SAVED')),
}
PAUSES={'B364_START.3','V364_START.2','V364_NAME.3','M364_START.3','E364_START.3'}
def name(edge):return (edge.get(MARK) or {}).get('name')
def local_met(raw,region):
 from app.domains.world import progression222 as p,adventure164 as adv
 for k in p.LOCAL.get(region,()):
  story=adv.catalogue(raw).get(k) or {};valid={e['id'] for e in story.get('endings',[])}
  if valid & set((raw.get(STATE) or {}).get(k,{}).get('endings',())):return True
 return False

def eligible(raw,story,edge):return bool(story.get('regional364') and local_met(raw,story['region']) and edge.get('solved'))
def start(raw,story,saved):
 saved['regional364']=True
 from app.domains.world import wisdom266
 wisdom266.mark(raw,'regional364')

def begin(edge,saved,story,action):
 from app.domains.world import survival
 row=THREATS.get(action);survival.check(row and row[0]==story['id'] and row[1]==saved.get('stage') and not edge.get(MARK) and not edge.get('foe'),'Схватка сейчас недоступна')
 sid,src,after,title,hp,flags=row;edge[MARK]={'story':sid,'source':src,'after':after,'name':title,'flags':list(flags),'action':action};edge['foe']=hp

def settle(raw,edge,outcome):
 marker=edge.pop(MARK,None)
 if not marker:return
 row=(raw.get(STATE) or {}).get(marker['story'])
 if not row:return
 if outcome=='victory':
  row['flags']=sorted(set(row.get('flags',()))|set(marker['flags']));row['stage']=marker['after'];edge['adventure164']={'id':marker['story'],'stage':row['stage']}
 else:
  if outcome=='defeat' and marker['story']=='ADV_366_RAID':edge['raid366Defeat']=True
  row['stage']=marker['source'];edge.pop('adventure164',None);edge['sideUsed164']=True
 row.setdefault('battle364',[]).append({'action':marker['action'],'outcome':outcome})

def record_strike(char,edge,items,damage):
 if not edge.get(MARK) or damage<=0:return
 from app.domains.crafting import cudgel266
 marker=edge[MARK];stick=next((i for i in items if cudgel266.exact(i) and cudgel266.owned(char,i) and i.equipped_slot=='MAIN_HAND' and i.durability>0),None)
 if stick:
  key='regional364:'+marker['action'];cudgel266.record_use(char,key,'road',stick,category='dangerous',location='Дорога',opponent=marker['name'])
  if edge.get('foe',0)<=0:cudgel266.record_result(char,stick,key,'victory',opponent=marker['name'])

def followup(raw,story,edge,alive):
 from app.domains.world import progression222 as p,author323t
 if not alive or not p.pilot(raw) or story['id'] not in p.LOCAL.get(story['region'],()) or p.conflict_done(raw,story['region']):return None
 pair=p.CONFLICT363.get(story['region']);s=author323t.load(364).get(pair[0]) if pair else None
 return s if s and not (raw.get(STATE) or {}).get(s['id'],{}).get('lastEnding') and eligible(raw,s,edge) else None

ECHO={
 'END_364_FOREST_WIN':'На обратной тропе люди разбирают валежник у пня.',
 'END_364_FOREST_PEACE':'Дровосек протягивает дощечку: «Живой? Тогда распишись. У нас вчера двое мёртвых за хворостом приходили».',
 'END_364_VILLAGE_PEACE':'На столе стоит лишняя миска с паром. Хозяйка держится поодаль.',
 'END_364_VILLAGE_WIN':'В доме тихо. За воротами снова раздаётся стук.',
 'END_364_MILL_WIN':'У печи сушат оставшиеся мешки. Мука, размокшая внизу, не вернулась.',
 'END_364_MILL_PEACE':'На весах мельницы лежит контрольный камень.',
 'END_364_RIFT_SAVED':'У спуска люди сверяют услышанные имена. Не все здесь были свидетелями приказа.',
 'END_364_RIFT_WITNESS':'На бересте осталась отметка об услышанном имени, не обвинение.'}
def finalize(raw,story,ending):
 if not story.get('regional364') or ending not in ECHO:return
 d=raw.setdefault('roadStories164Deferred',{});key=story['id']+':echo364';seen=d.setdefault('seen',[])
 if key not in seen:seen.append(key);d.setdefault('echoes',{})[key]={'due':raw.get('journeys',0)+1,'text':ECHO[ending],'region364':story['region']}
