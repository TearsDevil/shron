"""Release criterion for native 30-cycle 390 px stability evidence.
Milestone GC is diagnostic only; ordinary samples are retained by the probe.
"""
import json,sys
from pathlib import Path
data=json.loads(Path(sys.argv[1]).read_text())
assert data['mode']=='full' and data['cycles']>=30 and data['probe'] is True and not data['observeBefore']
r=next(r for r in data['resident'] if r['size']=='390x844')
assert len(r['cycles'])>=30 and not r.get('failure') and not r['errors'] and not r['assets']
assert len(r['pauses'])>=30
milestones=[r['cycles'][i-1]['postDiagnosticGC'] for i in (1,5,10,20,30)]
nodes=[m['dom']['nodes'] for m in milestones];listeners=[m['dom']['jsEventListeners'] for m in milestones]
# Allow small asynchronous layout/cache jitter; the old +36/cycle fails by a
# wide margin. Look at all warm samples, not just one lucky final reading.
assert max(nodes[1:])-min(nodes[1:])<=24 and nodes[-1]-nodes[1]<=12,('unbounded DOM',nodes)
assert max(listeners[1:])-min(listeners[1:])<=24,('listener growth',listeners)
assert len({(m['bitmapPages'],m['bitmapBytes']) for m in milestones[1:]})==1,('atlas growth',milestones)
heaps=[m['cdp']['JSHeapUsedSize'] for m in milestones]
# Bound late retained JS growth after warmup; early cache/module warmup is
# allowed. No requirement to force GC between ordinary cycles.
assert heaps[-1]-heaps[-2]<=max(2*1024*1024,heaps[-2]*.10),('late retained JS growth',heaps)
assert all(m['mapOwnedImages']['count']==0 and m['mapCanvasMemory']['live']<=1 and m['mapCanvasMemory']['backingBytes']<=16 for m in milestones), 'live parked map resources'
for p in r['pauses']:
    assert p['checks']['webglLiveDelta']==0 and all(v for k,v in p['checks'].items() if k!='webglLiveDelta'),p['checks']
assert all(m['dom']['documents']==1 for m in milestones)
print(json.dumps({'DOM':nodes,'listeners':listeners,'heap':heaps,
 'atlasPages':[m['bitmapPages'] for m in milestones],'postGC_diagnostic_only':True},indent=2))
