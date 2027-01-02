#!/usr/bin/env python
import asyncio, json, os, pathlib, re, shutil, subprocess, threading,time
from collections import Counter
from fastapi import FastAPI
from fastapi.responses import FileResponse
from app.core.static_assets import BuildAssets
import uvicorn
from playwright.async_api import async_playwright
root=pathlib.Path(__file__).resolve().parents[2]
front=root/'frontend'; qa=root/'qa/703'; dist=front/'dist-audit703'; proof=pathlib.Path(os.environ.get('AUDIT703_PROOF','/tmp/SHR-703-proof'));proof.mkdir(exist_ok=True,parents=True)
def build():
    docker=(root/'Dockerfile').read_text()
    flags=dict(re.findall(r'\b(VITE_\w+)=([01])',docker))
    profile=json.loads((root/'qa/release096/release-flags.json').read_text())
    for k in profile['build_args_one']:
        flags[k]='1'
    (proof/'flags.json').write_text(json.dumps(flags,indent=2))
    entry=front/'src/audit703.tsx'; shell=front/'audit703.html'
    if entry.exists() or shell.exists():raise RuntimeError('Audit entry already exists; refusing to overwrite')
    shutil.copy(qa/'ArtRegistryHarness.tsx',entry);shutil.copy(qa/'audit-harness.html',shell)
    try:
        subprocess.run(['node','--input-type=module','-e','import {build} from "vite"; await build({build:{copyPublicDir:false,outDir:"dist-audit703",rollupOptions:{input:"audit703.html"}}})'],cwd=front,env={**os.environ,**flags},check=True)
        subprocess.run(['cp','-aln',str(front/'public/assets')+'/.',str(dist/'assets')+'/'],check=True)
    finally:
        (front/'src/audit703.tsx').unlink(missing_ok=True);(front/'audit703.html').unlink(missing_ok=True)
app=FastAPI()
@app.get('/')
def index():return FileResponse(dist/'audit703.html')
async def audit():
    all_rows=[];errors=[];browser_errors=[]
    async with async_playwright() as p:
        browser=await p.chromium.launch(executable_path=os.environ.get('AUDIT703_CHROME','/tmp/chromium'),args=['--no-sandbox','--disable-dev-shm-usage','--enable-unsafe-swiftshader','--use-angle=swiftshader','--disable-gpu-sandbox','--in-process-gpu','--no-zygote','--single-process'])
        page=await browser.new_page(viewport={'width':1260,'height':920},device_scale_factor=1)
        page.on('response',lambda r:errors.append({'url':r.url,'status':r.status}) if r.status>=400 else None)
        page.on('pageerror',lambda e:browser_errors.append(str(e)))
        n=0;i=0
        while i==0 or i*48<n:
            await page.goto(f'http://127.0.0.1:18830/?page={i}',wait_until='networkidle')
            await page.wait_for_function('window.auditTotal&&window.auditRows&&window.auditRows().length>0')
            n=await page.evaluate('window.auditTotal')
            await page.wait_for_function('window.auditRows().every(r=>r.complete && r.width>0)',timeout=12000)
            await page.wait_for_timeout(250)
            rows=await page.evaluate('window.auditRows()');all_rows+=rows
            await page.screenshot(path=str(proof/f'page-{i+1:02}.png'),full_page=True);i+=1
        await browser.close()
    assert len(all_rows)==n and len({x['key'] for x in all_rows})==n
    assert len([x for x in all_rows if x['context']=='owner'])==len(json.loads((qa/'catalogue-input.json').read_text())['identities'])
    assert not browser_errors,browser_errors
    (proof/'observed.json').write_text(json.dumps({'total':n,'rows':all_rows,'http_errors':errors,'browser_errors':browser_errors},indent=2,ensure_ascii=False))
    print('PASS',n,Counter(x['context'] for x in all_rows),'HTTP errors',len(errors))
if __name__=='__main__':
    build();app.mount('/assets',BuildAssets(dist));config=uvicorn.Config(app,host='127.0.0.1',port=18830,log_level='warning');server=uvicorn.Server(config)
    t=threading.Thread(target=server.run,daemon=True);t.start();time.sleep(0.6)
    try:asyncio.run(audit())
    finally:server.should_exit=True;t.join(timeout=4)
