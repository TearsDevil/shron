"""Personal author NPC aftermath: confirmed F ending, no terminal picker; one committed visit at a time."""
from app.domains.world import fate201,life153,campaign396
STATE='roadStories164';NPC='npc365'
PEOPLE={'two':'ustya','one':'pelageya','exodus':'nikifor','flood':'pelageya','dawn':'ustya'}
NAMES={'ustya':'Устя','pelageya':'Пелагея','nikifor':'Никифор'}
LOSS={'ustya':'На двери висит обруч. Внутри на щепке вырезано имя Усти. Дежурный снял с тебя её поручение.', 'pelageya':'У весов поставили её кружку. В неё по одному складывают номерки. Дежурный берёт книгу и открывает на нужной странице.', 'nikifor':'На козлах лежит недоделанная ступица. По ободу каждый из артели вырезал по букве его имени. Поклажу теперь принимает обозный.'}

def outcome(raw):
 f=campaign396.row(raw,359);w=f.get('world396') or {};k=w.get('ending')
 return k if k in PEOPLE and f.get('lastEnding')=='END_359_'+k.upper() and f['lastEnding'] in f.get('endings',()) else None

def status(raw,branch):return ((raw.get(NPC) or {}).get(PEOPLE[branch]) or {}).get('status','unmet')
def eligible(raw,story,edge):
 branch=story['aftermath365'];row=(raw.get(STATE) or {}).get(story['id']) or {};f=campaign396.row(raw,359)
 if outcome(raw)!=branch or life153.spirit(raw) or fate201.away(raw) or row.get('lastEnding') or not edge.get('solved'):return False
 st=status(raw,branch)
 if st in ('captive','absent','unknown') or st=='dead' and not row.get('stage'):return False
 return int(raw.get('journeys',0))>int(row.get('lastVisit365',f.get('lastTurn',0)))

def start(raw,story,saved):
 branch=story['aftermath365'];k=PEOPLE[branch];states=raw.setdefault(NPC,{})
 if k not in states:states[k]={'status':'alive','introduced':story['id']}
 saved['aftermath365']=branch
 from app.domains.world import wisdom266
 wisdom266.mark(raw,'aftermath365')

def scene(raw,story,saved,sc):
 branch=story['aftermath365'];st=status(raw,branch)
 if st=='dead':
  return {**sc,'title':'Разлука','text':LOSS[PEOPLE[branch]],'choices':[dict(id='R365.LOSS',label='Принять весть',result_text='Личное поручение снято, прежние записи сохранены.',requirements=[],set_flags=[],effects=[],next_scene=None,ending_id='END_365_'+branch.upper()+'_LOSS')]}
 if st in ('captive','absent','unknown'):
  return {**sc,'text':'На месте ждёт дежурный. Личный разговор пока недоступен.','choices':[dict(id='R365.WAIT',label='Отложить встречу',result_text='Личная встреча отложена без штрафа.',requirements=[],set_flags=[],effects=[],next_scene=sc['id'],ending_id=None)]}
 return sc

def resolve(raw,story,saved,choice):
 if choice['id']!='R365.WAIT':saved['lastVisit365']=int(raw.get('journeys',0))
 return choice

def finalize(raw,story,saved,end):
 branch=story['aftermath365'];code=end.removeprefix('END_365_').lower()
 if saved.get('local365'):return
 state={'branch':branch,'result':code,'personalNpc':PEOPLE[branch],'orderIdentity':'unchanged','sharedStock':'unchanged','repeatPaid':False}
 if code.endswith('_loss'):state['personalPromise']='cancelled';state['handoff']='duty';state['location']='existing'
 else:
  state.update(personalPromise='fulfilled' if code in ('two0a','exodus0a') else 'closed',location='existing')
  if code in ('two0b','one0b','exodus0b','flood0b','dawn0b'):state['nextVoluntaryCheck']={'two0b':'witness','one0b':'keeper','exodus0b':'receipt','flood0b':'presence','dawn0b':'secondObserver'}[code]
  if code in ('two0a','dawn1b'):state['memento']='nail' if code=='two0a' else 'paddle'
 saved['local365']=state
