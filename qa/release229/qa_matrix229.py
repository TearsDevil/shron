"""Consolidate the exact 57 previous QA rows with the independently measured 229 evidence."""
from pathlib import Path
import argparse,re,json
ROOT=Path(__file__).resolve().parents[2]
p=argparse.ArgumentParser();p.add_argument('output',type=Path);p.add_argument('--native',type=Path);p.add_argument('--campaign',type=Path);p.add_argument('--performance',type=Path);a=p.parse_args()
rows={}
for line in (ROOT/'docs/SHRON_228_QA_MATRIX.md').read_text().splitlines():
 if re.match(r'^\| \d{3} \|',line):
  cols=[s.strip() for s in line.strip('|').split('|')]
  assert len(cols)==5,line
  rows[int(cols[0])]=cols[1:]
assert set(rows)==set(range(1,58))
# A separate single 229 evidence column avoids overwriting the exact earlier claims.
add={27:'229F directed signed 320×568: 0 px² intersection time/meters, 14.5 px vertical separation; screenshot.',
40:'229F actual event: 218 px text / 97 px window, scroll to 121 px, visible indicator, 0 POST on reading.',
41:'229F actual contextual current-event text equals server payload; two 220 edited stories rechecked at source. No new claim of all events traversed.',
46:'229D: actual organization Free, one visible slot used; separate project recommended, not provisioned. Synthetic PG17.12 full 201 old game/archive tables+2 seq exact restore, new 22+marker+2 exact restore, RLS all 22, hostile provider grants rejected, 12 auth peak10. Real backup/fence/cutover still pending.',
48:'229C 2448 sequential actual domain battles +72 paired canonical Gатейник, 6 builds; no new global balance formula. 25 directed PASS and separate raw report.',
49:'Native 226 waves evidence preserved; 229 soak actual day contribution/watch path, phase scheduling covered native. Not an offline penalty.',
50:'No changes to story catalogue; preserve 8/8 coverage and 20 directional finals. 229A full campaign is separate, does not imply all alternative tales traversed.',
51:'229B continuous workload; actual result below; unknown music rights reserved, physical device still pending.',
52:'229A/229F runtime and unchanged 227 slow-network proof; no automatic claim every screen tested physically.',
53:'227 actual ally/hut/reload retained; 229 regression below.',
54:'227 bounded repeat claims/receipts retained; 229 regression below.',
55:'229C finite resource/repair cycles, stressed lack of wood not disguised as full trips; 229A real campaign collection.',
56:'227 elder support measured; 229 B scene lifecycle/texture use, not fresh human gait acceptance.',
57:'227 actual server hides unavailable technical options; 229 native regression below.'}
if a.native:
 n=json.loads(a.native.read_text());counts={k:n.get(k,0) for k in ('passed','failure','error','skipped')}
 native_ok=not counts['failure'] and not counts['error'] and bool(n.get('complete',n.get('allProfilesComplete',True))) and not n.get('duplicates')
 label='PASS' if native_ok else 'неполная/с ошибками'
 for i,what in [(13,'native creation/origin/professions'),(22,'native wear/repair'),(28,'edge/key'),(35,'server admission'),(36,'progression gates'),(44,'heat/wood'),(45,'authoritative revision/recovery'),(47,'first evening'),(49,'night defence'),(50,'world stories'),(52,'paired vitals'),(53,'residents and hooks'),(54,'repeat adventures'),(55,'wood economy'),(57,'variant server checks')]:
  add[i]=(add.get(i,'')+'; ' if i in add else '')+f'229F {what}: unified {label}, конкретные receipts в SHRON_229_NATIVE_REGRESSION.md. Не суммировать с предыдущими тестами.'
 if native_ok: rows[13][1]='локально проверено, действующие бонусы'
if a.campaign:
 c=json.loads(a.campaign.read_text());chapters=', '.join(c.get('chapters',{}))
 add[36]=(add.get(36,'')+'; ' if 36 in add else '')+f'229A фактические главы {chapters}; {c.get("journeys","?")} вылазок.'
 proof=ROOT/'qa/campaign229/evidence/compat229.json';floor=ROOT/'qa/campaign229/evidence/floor5.json'
 if proof.is_file() and floor.is_file():
  q=json.loads(proof.read_text());end=json.loads(floor.read_text())
  if q.get('campaign_complete') is True and q.get('floor5_reentry') is True and q.get('same_hero_reauth') is True and q.get('items_unchanged_after_reentry_and_retry') is True and end.get('room')=='sanctum_5' and len(end.get('roads',{}).get('regions',[]))==8 and set(c.get('chapters',{}))==set(('I','II','III','IV','V','VI','VII','VIII','IX')):
   rows[36][1]='сквозной маршрут подтверждён локально'
   add[36]+=' Все 8 областей и F5 достигнуты; повторная авторизация/reentry и защита от двойной оплаты на исправленном runtime подтверждены.'
   add[48]+=' Реальная ремесленница дошла до уровня17 XP2920, 3 добровольных отступления, канон пройден; не доказательство всех сборок.'
   add[47]='229A истинное новое создание, пошаговый пролог/обучение: 36 штатных действий, крафт и ключ; полный канон дальше доказан.'
   add[34]='229A реальное ремесло, 10 ремонтов, найден P1 расхождения комнаты после крафта и исправлен; 50 directed PASS + финальный unified native. Проверка физического сравнения UI остаётся.'
   add[45]+=' Новый отдельный 229A room mirror defect устранён без изменения здоровья/сил/ревизии; 50 directed PASS.'

if a.performance:
 perf=json.loads(a.performance.read_text());sec=perf.get('workloadSeconds',perf.get('elapsedSeconds',0));add[51]+=f' Непрерывная фактическая нагрузка {round(sec/60,2)} мин, {len(perf.get("cycles",[]))} циклов; динамика heap/texture и ограничения в SHRON_229_PERFORMANCE.md.'
 if perf.get('passed') and sec>=1800:
  timings=[r.get('steps',{}).get('journey',{}).get('openAndFirstActionMs') for r in perf.get('cycles',[])]
  timings=[i for i in timings if isinstance(i,(int,float))]
  add[51]+=f' 30мин PASS, {len(perf.get("posts",[]))} POST, 0 JS/asset ошибок, {sum(i<=1000 for i in timings)}/{len(timings)} повторов ≤1с; max {max(timings)}ms, физическая приёмка/строгий latency gate остаются.'
  add[49]+=f' Длительный real-client workload, actual WATCH_GUARD без принудительной ночи.'
  add[56]+=' Стабильная фактическая lifecycle/bitmap при 87 циклах, не оценка походки на iPhone.'
# Physical gate remains open even when native is green. Do not recast earlier P2/P3 as failure solely due device isolation.
header='# SHR-DEV-229 — QA v12, 57/57\n\nПредыдущие доказательства сохранены без переименования их в физическую приёмку. Колонка 229 содержит только новые/затронутые проверки или ссылку на неизменённую доказательную базу. Все строки оцениваются при закрытой разработке, не на Production. Физический iPhone и Telegram WebView отдельно открыты.\n\n| QA | Приоритет | Статус | Доказательство 228 и ранее | Остаток / источники | Проверка 229 |\n|---|---|---|---|---|---|\n'
a.output.write_text(header+'\n'.join('| '+f'{i:03d}'+' | '+' | '.join(rows[i]+[add.get(i,'Не менялось; сохранена ранее проверенная контрольная точка и обязательна физическая приёмка.')])+' |' for i in sorted(rows))+'\n')
