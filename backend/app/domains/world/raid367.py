"""One native custody episode, optional author continuation only after a committed held result."""
from copy import deepcopy
from app.core.config import settings
from app.domains.world import fate200,raid366
ID=raid366.ID;ROOT='R367_CELL';FAMILY='raid367';ROOTS=(ROOT,'R367_FRIEND','R367_BETRAY')
FLAGS=['raid367_son_saved','raid367_held_son','raid367_mute','raid367_pair','raid367_alone','raid367_paper','raid367_returned']

def extend(data):
 def fx(t,**kw):return {'type':t,**kw}
 def fl(k):return fx('flag',name=k)
 def out(id,text,*,next=None,end=None,when=None,priority=0,effects=()):
  x=dict(id=id,priority=priority,weight=1,result_text=text,effects=list(effects),xp=0);x['next_scene' if next else 'ending_id']=next or end
  if when:x['when']=when
  return x
 def c(id,label,*o):return dict(id=id,label=label,outcomes=list(o))
 def s(id,title,text,*cs):return dict(id=id,title=title,text=text,location='Острог: соляной двор',art='ART204_06_PRISON_CELL.jpg',choices=list(cs))
 def gte(k,v):return {'gte':[k,v]}
 def ok(n=6):return {'all':[gte('state.stamina',n),{'any':[gte('stat.dexterity',8),gte('stat.strength',8),gte('stat.will',8)]}]}
 def effort(n):return fx('stamina',delta=-n)
 def wait(id):return c(id,'Сберечь силы до следующей смены',out('O_'+id,'Засов остался закрыт. Дальше — обычные события острога.',end='END_SENTENCE'))
 def escape(id,label,flag,end,prose):return c(id,label,out('O_'+id+'_YES',prose,end=end,priority=70,when=ok(),effects=[effort(6),fl(flag),fx('release')]),out('O_'+id+'_NO','Сторож заметил движение. Ты остался за дверью.',end='END_CAUGHT',effects=[effort(2)]))
 nodes=[
 s(ROOT,'Третья зарубка','В щель видно, как сторож ставит на бирке третью зарубку. Так он отмечает вещи тех, за кем не придут. На ремне сына Домны уже две.',c('C367_CELL_LEDGER','Показать на неверную строку в описи',out('O367_CELL_LEDGER','Писарь подвинул опись.',next='R367_LEDGER')),c('C367_CELL_SIGNAL','Отстучать колёсный скрип Клима',out('O367_CELL_SIGNAL','Отозвался знакомый ритм.',next='R367_SIGNAL')),wait('C367_CELL_WAIT')),
 s('R367_FRIEND','Онисим у двери','Онисим узнал прежнюю помощь. «Ты мне в прошлый раз воды дал. Я кружку так и не вернул». Из-под доски выезжает жестяная кружка.',c('C367_FRIEND_PASS','Поддеть щеколду и придержать дверь соседу',out('O367_FRIEND_PASS','Онисим придержал створку.',next='R367_PASS',when=gte('state.stamina',4),priority=50,effects=[effort(4)]),out('O367_FRIEND_FAIL','Сил не хватило. Сосед не стал рисковать.',end='END_CAUGHT')),escape('C367_FRIEND_ALONE','Перерезать свои путы и уйти одному','raid367_alone','END_367_ALONE','Ты выскользнул в колею. Судьба оставшегося неизвестна.'),wait('C367_FRIEND_WAIT')),
 s('R367_BETRAY','Имя Федота','Дощечка с именем Федота у того же свидетеля. «Тебе бы писарем служить. Прежних показаний не забыли». Из сеней несут опись.',c('C367_BETRAY_LEDGER','Потребовать сверку вещей жестом',out('O367_BETRAY_LEDGER','Писарь подвинул опись, не открывая двери.',next='R367_LEDGER')),wait('C367_BETRAY_WAIT')),
 s('R367_LEDGER','Чужая подпись','Писарь предлагает скрепить пальцем чужое имя. На косяке предупреждение: «Кто за другого ответит, тот своим голосом поплатится». В миске вместо чернил чёрная вода.',
 c('C367_LEDGER_MUTE','Поставить палец за сына Домны',out('O367_LEDGER_MUTE','Сына выпускают по твоей отметке. Голос не слушается. Писарь запирает дверь.',end='END_SENTENCE',effects=[fl('raid367_son_saved'),fl('raid367_mute'),fx('curse',code='mute')])),
 c('C367_LEDGER_PASS','Показать метки и поддеть засов, пока их сверяют',out('O367_LEDGER_PASS','Засов поддался. У выхода висит опись.',next='R367_PASS',priority=60,when=ok(5),effects=[effort(5)]),out('O367_LEDGER_FAIL','Караул отобрал дощечку, дверь осталась закрыта.',end='END_CAUGHT',effects=[effort(2)])),
 c('C367_LEDGER_WORK','Отработать сверку описи и получить свои вещи (силы −8)',out('O367_LEDGER_WORK','Писарь сверил только твои удерживаемые строки и разрешил выход.',end='END_367_PAPER',priority=80,when=gte('state.stamina',8),effects=[effort(8),fx('return'),fl('raid367_paper'),fl('raid367_returned'),fx('release')]),out('O367_LEDGER_WORK_FAIL','Сил для работы пока не хватило. Опись осталась у писаря.',end='END_SENTENCE')),wait('C367_LEDGER_WAIT')),
 s('R367_SIGNAL','Ответ колеса','Два скрипа, пауза. За стеной отвечают тем же. Из-под соломы выбирается сын Домны. Вдвоём под телегой тесно.',c('C367_SIGNAL_SON','Пропустить его первым',out('O367_SIGNAL_SON','Рука с гвоздиками махнула из-под днища. Тебя пока удерживают.',end='END_SENTENCE',effects=[fl('raid367_son_saved'),fl('raid367_held_son')])),escape('C367_SIGNAL_ALONE','Выбраться первым','raid367_alone','END_367_ALONE','Ты выскользнул в колею. Судьба оставшегося пока неизвестна.'),wait('C367_SIGNAL_WAIT')),
 s('R367_PASS','Щеколда','Щеколда поддалась, пока сторож отвлёкся. У самого выхода висит опись. За стеной ждёт тот, кто стучал.',escape('C367_PASS_PAIR','Держать дверь до последнего','raid367_pair','END_367_PAIR','На свободе оказался и сосед. Изъятого сами не забирали.'),escape('C367_PASS_PAPER','Снять опись и уйти к воротам','raid367_paper','END_367_PAPER','Опись у тебя. Она сама не вернула ни одной вещи.'),wait('C367_PASS_WAIT'))]
 ends=[dict(id=k,title=t,description=d,success=False,category='survival',xpEligible=False) for k,t,d in [('END_367_ALONE','Выход одному','Освобождение подтверждено.'),('END_367_PAIR','Двое вышли','Освобождение подтверждено.'),('END_367_PAPER','Опись у ворот','Только штатная сверка определяет судьбу вещей.')]]
 return {**data,'raid367_roots':ROOTS,'flags':[*data['flags'],*FLAGS],'scenes':[*data['scenes'],*nodes],'endings':[*data['endings'],*ends]}

def resume(run,previous):
 origin=run.get('custodyOrigin286') or {};prev=previous or {}
 if origin.get('story')!=ID or prev.get('captivity')!='held' or prev.get('stage') or prev.get('ending') not in fate200.CAPTIVE_ENDINGS:return
 # Do not equate Onisim with Fedot or a generic helper. Only the exact prior
 # encounter in this custody run establishes presence/witness.
 choices=prev.get('decisions') or [];flags=set(prev.get('flags',()))
 fedot=any(d.get('stageId')=='D10' and d.get('choiceId')=='CD10_A' for d in choices) and 'prison_betrayed_fedot' in flags
 onisim=any(d.get('stageId')=='D09' and d.get('choiceId') in ('CD09_A','CD09_B') and d.get('outcomeId') in ('OD09_A_1','OD09_B_1') for d in choices) and 'prison_companion_helped' in flags
 target='R367_BETRAY' if fedot else 'R367_FRIEND' if onisim else ROOT
 seen=origin.setdefault('raid367Roots',[])
 # Keep earlier local choices, don't lose them on native resume. Only flags
 # already accepted in the same actual custody episode are retained.
 run['flags']=sorted(set(run.get('flags',()))|(flags&set(FLAGS)))
 if target not in seen:
  seen.append(target);run['stage']=target

def collect(raw,run):
 origin=run.get('custodyOrigin286') or {}
 if origin.get('story')!=ID:return
 r=raid366.row(raw)
 if not r:return
 flags=set(run.get('flags',()));mark=r.setdefault('custody366',{'history':[]})
 mark['phase']=run.get('captivity');mark['nativeEnding']=run.get('ending')
 for key,tag in [('raid367_held_son','heldson'),('raid367_mute','mute'),('raid367_pair','pair'),('raid367_alone','alone'),('raid367_paper','paper')]:
  if key in flags and tag not in mark['history']:mark['history'].append(tag)
 if run.get('captivity')=='held' and run.get('ending') and 'held' not in mark['history']:mark['history'].append('held')
 if 'raid367_son_saved' in flags:mark['son']='rescued'
 if 'raid367_returned' in flags:mark['returned']=True
 if run.get('stage') or run.get('captivity')=='held':return
 end=run.get('ending')
 if end=='END_DEATH':
  if not r.get('world366'):
   ending='END_366_DEAD';r.setdefault('endings',[]).append(ending);r['lastEnding']=ending;r['lastTurn']=raw.get('journeys',0);r['lastDecisions']=list(r.get('decisions',[]));r['lastFlags227']=list(r.get('flags',[]));r.pop('stage',None);raid366.finalize(raw,{'raid366':'raid'},r,ending)
  return
 if run.get('captivity')=='released' and end:
  k={'END_367_PAIR':'pair','END_367_ALONE':'alone','END_367_PAPER':'paper'}.get(end)
  if not k:k='mute' if 'mute' in mark['history'] else 'heldson' if 'heldson' in mark['history'] else 'held' if 'held' in mark['history'] else 'released'
  mark['released']=True;mark['actualResult']=k;r['flags']=sorted(set(r.get('flags',()))|{'FLAG_366_NATIVE_'+k.upper()});r['stage']='R366_AFTER'
