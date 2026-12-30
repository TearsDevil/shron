"""Personal raid, actual accepted story state and native life/ordinary encounter only."""
from app.domains.world import fate201,life153,curse202
from types import SimpleNamespace
STATE='roadStories164';ID='ADV_366_RAID';FLAG='raid366'
MAIN_ENDS={'kind','truth','lie','pair','paper','dead','defeat','alone','held','heldson','mute','released'}

def row(raw):return (raw.get(STATE) or {}).get(ID,{})
def outcome(raw):
 r=row(raw);e=r.get('lastEnding');local=r.get('world366') or {};k=local.get('result')
 return k if k in MAIN_ENDS and e=='END_366_'+k.upper() and e in r.get('endings',()) else None

def eligible(raw,story,edge):
 if not edge.get('solved') or fate201.away(raw) or life153.spirit(raw):return False
 k=story.get(FLAG);end=outcome(raw)
 return k=='raid' or k in ('lie','alone') and end==k and raw.get('journeys',0)>row(raw).get('lastTurn',0)

def start(raw,story,saved):
 saved[FLAG]=True
 from app.domains.world import wisdom266
 wisdom266.mark(raw,'raid366')

def scene(raw,story,saved,sc):
 # Character-global canonical curse is read, not copied into a new ledger.
 if 'mute' not in fate201.condition_state(SimpleNamespace(narrative=raw))['curses']:return sc
 choices=[]
 for c in sc['choices']:
  label=c['label']
  if c['id']=='R366_LIGHT.1':label='Махнуть фонарём караулу, указав на нож'
  if c['id']=='R366_ALARM.1':label='Записать только то, что видел'
  if c['id']=='R366_ALARM.2':label='Написать обвинение Домны'
  choices.append({**c,'label':label})
 return {**sc,'choices':choices}

def finalize(raw,story,saved,ending):
 kind=story.get(FLAG)
 if kind=='raid':
  k=ending.removeprefix('END_366_').lower()
  if k not in MAIN_ENDS or saved.get('world366'):return
  saved['world366']={'result':k,'event':'raid366:stone_mezha','son':'rescued' if 'FLAG_366_SON_SAVED' in saved.get('flags',()) or k=='lie' or (saved.get('custody366') or {}).get('son')=='rescued' else 'unknown','domna':'accused' if k=='lie' else 'free' if k in ('truth','kind') else 'unknown','paper':k=='paper','raidConfirmed':True}
 elif kind=='lie' and ending=='END_366_CORRECT':
  if row(raw).get('world366'):row(raw)['world366']['domna']='released';row(raw)['world366']['corrected']=True
 elif kind=='alone' and ending=='END_366_SEARCH':
  if row(raw).get('world366'):row(raw)['world366']['search']='requested'

def defeat(raw,edge,consequence):
 if not edge.pop('raid366Defeat',False):return ''
 r=row(raw)
 if not r or r.get('world366'):return ''
 k='dead' if (consequence or {}).get('lost_spark') else 'defeat';ending='END_366_'+k.upper();r.setdefault('endings',[]).append(ending);r['lastEnding']=ending;r['lastTurn']=raw.get('journeys',0);r['lastDecisions']=list(r.get('decisions',[]));r['lastFlags227']=list(r.get('flags',[]));r.pop('stage',None);r.pop('flags',None)
 finalize(raw,{FLAG:'raid'},r,ending)
 return 'Соль смыли. Кто открыл ворота, так и не узнали.'
