"""Sparse author habits and specialization evidence; no ranks or hidden counters exposed.
Only completed native story records with distinct IDs can qualify. Unmapped facts fail closed.
"""
from app.core.config import settings
KEY='character358'
HABITS={'word':'Держать слово','twice':'Смотреть дважды','burden':'Брать на себя','twist':'Изворачиваться','loyal':'Не бросать своего'}
SPECIAL={'trail':'Проводник без тропы','keeper':'Хранитель расписки','bank':'Береговой мастер','host':'Хозяин открытой двери','peace':'Разниматель'}
NAMES=HABITS|SPECIAL

def evidence(raw,key):
    rows=raw.get('roadStories164') or {}
    def complete(id,ends=None,flags=()):
        r=rows.get(id) or {};return bool(r.get('lastEnding') and (ends is None or r['lastEnding'] in ends) and set(flags)<=set(r.get('lastFlags227',[])))
    f=rows.get('ADV_325_FELIX_DEBT') or {};pledge=f.get('pledge332') or {}
    # Conservative, explicit pairs only. A mere offer or hearsay never counts.
    candidates={
      'word':(('ADV_325_FELIX_DEBT',bool(f.get('lastEnding') and pledge.get('state')=='returned')),('ADV_355_CAMPAIGN',complete('ADV_355_CAMPAIGN',{'END_355_DELEGATE'}) and bool(raw.get('rooferVisit349',{}).get('completed')))),
      'twice':(('ADV_354_CAMPAIGN',complete('ADV_354_CAMPAIGN',{'END_354_METHOD','END_354_TRUTH'},{'FLAG_CAM396_pipe'})),('ADV_329_AGLAYA',complete('ADV_329_AGLAYA',{'A_E2'},{'FLAG_RUMOR','FLAG_WITNESS'}))),
      'burden':(('ADV_350_CARGO',complete('ADV_350_CARGO',{'C350_BOTH','C350_PERSON'},{'FLAG_C350_PERSON'})),('ADV_336_BREAD',complete('ADV_336_BREAD',{'B_NEW'},{'FLAG_PROMISE'}))),
      'keeper':(('ADV_332_FELIX_WINTER',complete('ADV_332_FELIX_WINTER',{'W_PAID'}) and (f.get('winter332') or {}).get('resolution')=='paid'),('ADV_353_CAMPAIGN',complete('ADV_353_CAMPAIGN',{'END_353_PUBLIC'},{'FLAG_CAM396_ledger','FLAG_CAM396_witness'}) or complete('ADV_353_CAMPAIGN',{'END_353_PUBLIC'},{'FLAG_CAM396_ledger','FLAG_CAM396_tag'}))),
    }.get(key,())
    if len(candidates)!=2 or not all(ok for _,ok in candidates):return []
    return [id for id,_ in candidates] if len({id for id,_ in candidates})==2 else []

def eligible(raw,story):
    key=story.get('character358');return bool(key and settings.enable_author358t and evidence(raw,key) and key not in (raw.get(KEY) or {}).get('earned',{}))

def recognize(raw,key,source):
    from app.domains.world import survival
    e=evidence(raw,key);survival.check(bool(e),'Для этой беседы ещё нет подтверждённых поступков')
    book=raw.setdefault(KEY,{});earned=book.setdefault('earned',{})
    survival.check(key not in earned,'Это уже записано')
    earned[key]={'sources':e,'trial':source}
    if key in HABITS:book['active']=key
    from app.domains.world import wisdom266
    wisdom266.mark(raw,'character358')

def active(raw,key):return (raw.get(KEY) or {}).get('active')==key and key in (raw.get(KEY) or {}).get('earned',{})
def learned(raw,key):return key in (raw.get(KEY) or {}).get('earned',{})
