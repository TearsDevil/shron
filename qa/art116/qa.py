"""Small mobile browser QA + interactive recording. Run against the local bundle."""
import json,sys,time,os
from pathlib import Path
from playwright.sync_api import sync_playwright
target=sys.argv[1]
output=Path(sys.argv[2]); output.mkdir(parents=True,exist_ok=True)
record='--record' in sys.argv
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=os.getenv('CHROMIUM', '/usr/bin/chromium'),args=['--no-sandbox','--use-angle=swiftshader','--enable-unsafe-swiftshader','--enable-precise-memory-info'])
 kw=dict(viewport={'width':390,'height':844},device_scale_factor=3,is_mobile=True,has_touch=True)
 if record:kw.update(record_video_dir=str(output),record_video_size={'width':390,'height':844})
 ctx=b.new_context(**kw);page=ctx.new_page()
 url=page.on('pageerror',lambda e: print('page error',e,flush=True))
 page.goto(target,wait_until='load')
 page.wait_for_function('window.SHR116',timeout=20000)
 page.screenshot(path=str(output/'before.png'))
 fit=page.evaluate("""() => [...document.querySelectorAll('.action')].map(e=>{let r=e.getBoundingClientRect();return [r.x,r.y,r.width,r.height]})""")
 assert all(x>=0 and y>=0 and w>=44 and h>=44 and x+w<=391 and y+h<=845 for x,y,w,h in fit),fit
 for k in ['attack','guard','dodge','heavy','heavy','heavy']:
  loc=page.locator('button[data-action='+k+']')
  loc.tap(timeout=18000)
  page.wait_for_function("['ready','won'].includes(SHR116.measure().state.status)",timeout=20000)
  print(k,page.evaluate('SHR116.measure().state'),flush=True)
  if page.evaluate("SHR116.measure().state.status==='won'"):break
 page.wait_for_function("!document.querySelector('#finish').hidden",timeout=20000)
 page.screenshot(path=str(output/'victory.png'))
 q=page.evaluate('SHR116.measure()')
 assert q['state']['status']=='won' and 'block' in q['history'] and 'dodge' in q['history'],q
 log={'url':target,'bounds':fit,**q}
 page.locator('#restart').tap()
 assert page.evaluate('SHR116.measure().state.hp')==100
 assert page.evaluate('SHR116.measure().state.foe')==102
 print(json.dumps(log),flush=True)
 (output/'stats.json').write_text(json.dumps(log,indent=2))
 v=page.video
 ctx.close()
 if v:print(v.path(),flush=True)
 b.close()
