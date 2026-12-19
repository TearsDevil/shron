"""Public HTTP proof for SHR-RELEASE-083; no credentials or player writes."""
import concurrent.futures, json, os, re, hashlib, urllib.request, urllib.error, time
from pathlib import Path
from urllib.parse import quote
host='https://shron-game.onrender.com'
expected_sha=os.environ['EXPECTED_SHA']
expected=json.loads(Path('qa/shron083_assets_manifest.json').read_text())['files']
assert len(expected)==44 and re.fullmatch('[a-z0-9]{40}',expected_sha)
def get(path):
 with urllib.request.urlopen(urllib.request.Request(host+path,headers={'User-Agent':'Shron-083-Verification'}),timeout=14) as r:
  return r.status,r.headers.get_content_type(),r.read()
def wave():
 h=json.loads(get('/health')[2]); assert h['commit']==expected_sha and h['version']=='0.7.5',h
 assert h['mire_story_mode']=='on' and h['ridge_story_mode']=='on' and h['voices_live'],h
 q=json.loads(get('/ready')[2]); assert q.get('database_revision')=='0003_last_hearth' and q.get('status')=='ok',q
 launch=json.loads(get('/api/telegram/launch')[2]); assert launch.get('welcome_ready') and launch.get('menu_ready') and launch['bot_username'].lower()=='shrongamebot',launch
 return h,q
for attempt in range(5):
 try:
  health,ready=wave()
  break
 except (AssertionError,OSError,ValueError) as e:
  print(f'Attempt {attempt+1}: {e}',flush=True)
  if attempt==4: raise
  time.sleep(8)
try:
 urllib.request.urlopen(urllib.request.Request(host+'/auth/telegram',data=b'{}',headers={'Content-Type':'application/json'}),timeout=15)
except urllib.error.HTTPError as e:
 assert e.code==401,e.code
else:
 raise RuntimeError('Unsigned authentication not rejected')
html=get('/')[2].decode()
scripts=re.findall(r'<script[^>]+(?:src)=["\'](/assets/[^"\']+\.js)["\']',html)
assert scripts and '0.7.5' in ''.join(get(x)[2].decode() for x in scripts)
def asset(path):
 status,kind,b=get('/assets/'+quote(path))
 assert status==200 and kind in ('image/webp','application/octet-stream') and b[:4]==b'RIFF' and b[8:12]==b'WEBP' and len(b)==expected[path]['bytes'] and hashlib.sha256(b).hexdigest()==expected[path]['sha256'],path
 return len(b)
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
 total=sum(pool.map(asset,sorted(expected)))
print('SHR-083 LIVE VERIFIED',json.dumps({'health':health,'ready':ready,'client':'0.7.5','bot':'ShronGameBot','unsigned_auth_rejected':True,'webp':len(expected),'bytes':total},ensure_ascii=False))
