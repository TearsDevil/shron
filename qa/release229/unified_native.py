"""One reproducible native-suite plan, disjoint pytest node IDs per profile.
Each cohort creates a separate disposable loopback PG17.12. No external
database, env-file, real token, network request, publication or installation.
"""
from pathlib import Path
import argparse, json, subprocess, sys, os, time, xml.etree.ElementTree as ET
root=Path(__file__).resolve().parents[2]
p=argparse.ArgumentParser()
p.add_argument('--pg-bin',type=Path,required=True)
p.add_argument('--port',type=int,default=55464)
p.add_argument('--out',type=Path,required=True)
p.add_argument('--profile',action='append')
a=p.parse_args()
assert 55450<=a.port<=55469
out=a.out.resolve();out.mkdir(parents=True,exist_ok=True)
backend=root/'backend'
# These modules require deliberate different DSN or flag selection; guards are
# tested as written rather than weakening them. All other modules run once on
# the general signed Mire/Ridge-cohort fixture, with production-only flags off.
special={
 'ledger':('shron_mire063_ridge067',['--memory','--coop','--chronicle'],[
  'test_decision_memory196.py','test_decision_memory196_hooks.py',
  'test_coop156_integration.py','test_coop156_pinned_221.py','test_coop157_orchestration.py',
  'test_chronicle158.py','test_rune193.py','test_needs170.py','test_floor194.py',
  'test_adventure164.py','test_world_stories227.py','test_tale_discovery215.py']),
 'owner-generation':('shron_mire063_ridge067',[],['test_211b_compat090.py']),
 'release-guard':('shron_candidate211_release',[],['test_fate211_release_guard.py']),
 'captivity-recovery':('shron_candidate203_recovery',['--memory'],['test_fate203_recovery_transport.py','test_fate203_r2_property.py','test_fate203r2_prison.py',
  'test_fate208_return_gate.py','test_npc_reactions215.py','test_fate215_variants.py','test_tale_context215_native.py']),
 'ferry-experiment':('shron_candidate210_debt',[],['test_last_ferry210.py']),
 'voices':('shron_voices072',[],['test_voices072.py']),
 'inventory-sandbox':('shron_combat062_test',[],['test_combat_062.py']),
}
reserved={name for _,_,files in special.values() for name in files}
assert all((backend/'tests'/name).is_file() for name in reserved)
main=[f.name for f in sorted((backend/'tests').glob('test_*.py')) if f.name not in reserved]
profiles={'main':('shron_mire063_ridge067',[],main),**special}
assert sum(len(f) for _,_,f in profiles.values())==len(set(name for _,_,f in profiles.values() for name in f))
plan={'source':subprocess.check_output(['git','-C',str(root),'rev-parse','HEAD'],text=True).strip(),'profiles':{name:{'database':db,'flags':flags,'files':files} for name,(db,flags,files) in profiles.items()}}
planpath=out/'plan.json'
if a.profile and planpath.exists() and json.loads(planpath.read_text())!=plan:
 p.error('profile resume refused: output directory belongs to another SHA or cohort plan')
if a.profile and not set(a.profile)<=set(profiles):
 p.error('unknown profile')
planpath.write_text(json.dumps(plan,indent=2,ensure_ascii=False)+'\n')
for name,(db,flags,files) in profiles.items():
 if a.profile and name not in a.profile:continue
 cmd=[sys.executable,str(root/'qa/release228/native_suite.py'),'--pg-bin',str(a.pg_bin.resolve()),'--port',str(a.port),'--database',db,'--out',str(out/(name+'.log')),'--junit',str(out/(name+'.xml')),*flags,*('tests/'+f for f in files)]
 for suffix in ('.xml','.log','.exit'):
  (out/(name+suffix)).unlink(missing_ok=True)
 print('Running',name,len(files),flush=True)
 start=time.monotonic();result=subprocess.run(cmd,cwd=root)
 print(name,'status',result.returncode,'seconds',round(time.monotonic()-start,1),flush=True)
 (out/(name+'.exit')).write_text(str(result.returncode))
# Aggregate from actual testcase receipts, never sum overlapping pytest summaries.
rows={};duplicates=[]
for name in profiles:
 f=out/(name+'.xml')
 if not f.exists():continue
 for case in ET.parse(f).getroot().iter('testcase'):
  ident=case.get('classname','')+'::'+case.get('name','')
  if ident in rows:duplicates.append(ident);continue
  kind=next((k for k in ('failure','error','skipped') if case.find(k) is not None),'passed')
  node=case.find(kind)
  rows[ident]={'profile':name,'result':kind,'message':(node.get('message','') if node is not None else '')[:600]}
summary={k:sum(r['result']==k for r in rows.values()) for k in ('passed','failure','error','skipped')}
summary['uniqueReceipts']=len(rows);summary['duplicates']=duplicates
summary['profileExit']={name:int((out/(name+'.exit')).read_text()) for name in profiles if (out/(name+'.exit')).exists()}
summary['missingProfiles']=[name for name in profiles if not (out/(name+'.xml')).exists() or not (out/(name+'.exit')).exists()]
summary['complete']=not summary['missingProfiles']
summary['nonpassing']={k:v for k,v in rows.items() if v['result']!='passed'}
(out/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({k:v for k,v in summary.items() if k!='nonpassing'},ensure_ascii=False))
sys.exit(1 if duplicates or not summary['complete'] or summary['failure'] or summary['error'] or any(summary['profileExit'].values()) else 0)
