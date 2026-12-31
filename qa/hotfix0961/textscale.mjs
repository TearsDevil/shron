import {chromium} from "playwright-core";import assert from "node:assert/strict";
const b=await chromium.launch({executablePath:process.env.CHROME||"/tmp/chromium",headless:true,args:["--no-sandbox","--disable-dev-shm-usage"]});
try{for(const width of [320,390])for(const scale of [1.5,2]){const p=await b.newPage({viewport:{width,height:420},isMobile:true,hasTouch:true,deviceScaleFactor:1});await p.goto('http://127.0.0.1:5187/hf0961.html?count=10&effects&magic&drawer&zero');
await p.locator('.battle098-action').first().waitFor();await p.evaluate(scale=>{let rows=Array.from(document.querySelectorAll('.battle098-top *, .battle098-bottom *')).map(e=>[e,parseFloat(getComputedStyle(e).fontSize)]);for(let [el,size] of rows)if(size>0)el.style.fontSize=(size*scale)+'px'},scale);
for(const key of ['[data-stat=health]','[data-stat=energy]','.battle098-resync']){const r=await p.locator(key).boundingBox();assert.ok(r&&r.x>=0&&r.x+r.width<=width+1&&r.y>=0&&r.y+r.height<=421,JSON.stringify({key,r,width,scale}))}
const buttons=p.locator('.battle098-action');assert.equal(await buttons.count(),10);
await p.screenshot({path:'/tmp/hf-shots/p0text0961-'+width+'-'+scale+'.png'});
for(const el of await buttons.all()){await el.scrollIntoViewIfNeeded();assert.ok(await el.evaluate(e=>{let r=e.getBoundingClientRect(),at=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);return at===e||e.contains(at)}),JSON.stringify({id:await el.getAttribute('data-battle-action'),width,scale}))}
await p.close();console.log('PASS',width,scale);}
}finally{await b.close()}
