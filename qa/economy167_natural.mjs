/** Follow the genuine equipment160_natural.mjs route, then test workshop operations
 * with the very same new character. No material, health, skill or story fixtures.
 * Loopback disposable PostgreSQL only; the existing QA rest-clock wrapper is used.
 */
import assert from 'node:assert/strict';
import {createHmac} from 'node:crypto';
import {readFileSync,writeFileSync,renameSync,existsSync} from 'node:fs';
import {request} from 'playwright-core';
const bot='123456:LOCAL_TEST_BOT';
assert.equal(process.env.APP_ENV,'development');assert.equal(process.env.BOT_TOKEN,bot);
const db=new URL(process.env.DATABASE_URL),origin=process.env.SHRON_MIRE_API;
assert.equal(db.hostname,'127.0.0.1');assert.ok(/^\/shron_mire063_natural_[a-z0-9_]+$/.test(db.pathname));
assert.equal(new URL(origin).hostname,'127.0.0.1');
const id=Number(process.env.SHRON_NATURAL_ID);assert.ok(id>0);
const clock=process.env.SHRON_IDLE_CLOCK;assert.ok(clock&&existsSync(clock));
const output=process.env.SHRON_ECONOMY_METRICS;
const api=await request.newContext({baseURL:origin});
const init=new URLSearchParams({auth_date:String(Math.floor(Date.now()/1000)),user:JSON.stringify({id,first_name:'Ива'})});
init.set('hash',createHmac('sha256',createHmac('sha256','WebAppData').update(bot).digest()).update([...init].sort().map(([k,v])=>k+'='+v).join('\n')).digest('hex'));
const login=await api.post('/auth/telegram',{data:{init_data:init.toString()}});assert.equal(login.status(),200,await login.text());
const headers={Authorization:'Bearer '+(await login.json()).access_token};
const metrics={checks:[],errors:[],extraTrips:0};
const log=(name,data)=>{const value={name,...data};metrics.checks.push(value);console.log(JSON.stringify(value));if(output)writeFileSync(output,JSON.stringify(metrics,null,2))};
async function read(path){const r=await api.get(path,{headers});assert.equal(r.status(),200,path+' '+await r.text());return r.json()}
const rawPost=async(path,data)=>api.post(path,{headers,data});
async function post(path,data){const r=await rawPost(path,data);assert.equal(r.status(),200,path+' '+JSON.stringify(data)+' '+await r.text());return r.json()}
const hut=async()=> (await read('/hut/snapshot')).me;
const book=async()=>read('/crafting/book');
const inventory=async()=> (await hut()).inventory;
const stock=items=>Object.fromEntries([...items.reduce((m,i)=>m.set(i.template_code,(m.get(i.template_code)||0)+i.quantity),new Map())].sort((a,b)=>a[0].localeCompare(b[0])));
const diff=(before,after)=>{const a=stock(before),b=stock(after);return Object.fromEntries([...new Set([...Object.keys(a),...Object.keys(b)])].sort().filter(k=>(b[k]??0)!==(a[k]??0)).map(k=>[k,(b[k]??0)-(a[k]??0)]))};
const rows=items=>items.map(i=>[i.id,i.template_code,i.quantity,i.durability,i.max_durability,i.equipped_slot,i.quality_score,i.rarity]).sort((a,b)=>a[0].localeCompare(b[0]));
let main=await read('/v030/snapshot');
const v=async(action,extra={})=>main=await post('/v030/command',{revision:main.revision,action,...extra});
function faster(seconds){const next=clock+'.next';writeFileSync(next,String(Number(readFileSync(clock,'utf8'))+seconds));renameSync(next,clock)}
async function rest(){main=await read('/v030/snapshot');const m=await hut();assert.ok(!main.edge);faster(Math.max(main.recover??0,(m.max_hp-m.hp)*30,(m.max_stamina-m.stamina)*10,0)+2);await v('rest')}
async function floor(to){main=await read('/v030/snapshot');if(main.room===to)return;const r=await v(to==='izba'?'up':'down');const ms=r.route?.slice(1).reduce((n,p,i)=>n+Math.hypot(p[0]-r.route[i][0],p[1]-r.route[i][1])*3.5,0)??0;await new Promise(r=>setTimeout(r,Math.ceil(ms)+100));main=await read('/v030/snapshot');assert.equal(main.room,to)}
const config=name=>JSON.parse(readFileSync(new URL('../game_data/'+name,import.meta.url),'utf8'));
const recipes=config('recipes_riddles.json').recipes,shallow=config('survival_042.json');
async function collect(wanted){await floor('izba');await rest();await v('depart:overgrown_edge');metrics.extraTrips++;
 for(let n=0;n<8&&main.edge&&!main.edge.complete;n++){
  const e=main.edge;if(e.hp<29||e.energy<5)break;
  const entry=shallow.events.find(x=>x.title===e.event?.title);
  const score=c=>{let z=0;for(const o of entry?.choices.find(x=>x.id===c.id)?.possible_outcomes??[])z+=(o.weight??o.probability??1)*((o.loot_gain??[]).reduce((n,k)=>n+(wanted[k]??1),0)-(o.hp_damage??o.hp_loss??0)*.15);return z-.03*(c.stamina_cost??0)};
  const held=stock(await inventory());const opts=(e.event?.choices??[]).filter(c=>!c.unavailable&&(c.stamina_cost??0)<=e.energy&&Object.entries(c.supplies??{}).every(([k,n])=>(held[k]??0)>=n)).sort((a,b)=>score(b)-score(a));
  const next=e.enemy?'strike':e.event?(opts[0]?.id??'retreat'):e.exhausted?null:'explore';if(!next)break;await v(next);
 }
 if(main.edge)await v('home');}
async function gatherFor(code){const needs={};for(const k of Object.values(recipes[code].slots).filter(x=>typeof x==='string'))needs[k]=(needs[k]??0)+1;
 for(let i=0;i<5;i++){const s=stock(await inventory());const missing=Object.keys(needs).filter(k=>(s[k]??0)<needs[k]);if(!missing.length)return true;await collect(Object.fromEntries(missing.map(k=>[k,200])))}return false;}
async function craftSpare(code='knotted_cudgel'){
 for(let i=0;i<4;i++){
  if(!await gatherFor(code))return null;await floor('cellar_1');
  const before=await inventory(), b=await book(),slots=recipes[code].slots,find=k=>before.find(x=>x.template_code===k)?.id;
  const data={version:b.inventory_version,base_item_id:find(slots.base)};
  if(slots.binding)data.binding_item_id=find(slots.binding);if(slots.working_part)data.working_part_item_id=find(slots.working_part);
  const result=await post('/crafting/craft',data),after=await inventory();
  const replay=await rawPost('/crafting/craft',data);assert.equal(replay.status(),409,await replay.text());assert.deepEqual(rows(await inventory()),rows(after));
  const item=after.find(x=>x.template_code===code&&!before.some(y=>y.id===x.id));
  log('craft_replay',{code,outcome:result.result.outcome,delta:diff(before,after),replay:replay.status()});
  if(item&&['TRASH','COMMON','FINE'].includes(item.rarity)&&!['RARE','EPIC','LEGENDARY','MYTHIC','RELIC'].includes(item.display_rarity))return item;
 }return null;
}
async function followup(){
 await floor('izba');await rest();await floor('cellar_1');
 let small=null;
 for(let attempt=0;attempt<4;attempt++){
  const held=await inventory(),counts=stock(held);
  small=held.find(i=>i.repair_cost&&Object.values(i.repair_cost).reduce((a,b)=>a+b,0)===1&&i.durability>0&&i.durability<i.max_durability&&Object.values(i.equipment160?.repair_cost??recipes[i.template_code]?.repair_cost??{}).reduce((a,b)=>a+b,0)>1&&Object.entries(i.repair_cost).every(([k,n])=>(counts[k]??0)>=n));
  if(small)break;await collect({bast:100,hazel_rod:100,dry_branch:100,rags:100});await floor('cellar_1');
 }
 assert.ok(small,'Light repair candidate not naturally obtained');
 const before=await inventory(),b=await book(),quote=small.repair_cost;
 await post('/crafting/maintain',{item_id:small.id,version:b.inventory_version});
 const after=await inventory(),fixed=after.find(i=>i.id===small.id);assert.equal(fixed.durability,fixed.max_durability);assert.equal(small.quality_score,fixed.quality_score);assert.equal(small.rarity,fixed.rarity);
 const delta=diff(before,after);assert.deepEqual(delta,Object.fromEntries(Object.entries(quote).map(([k,n])=>[k,-n])));
 log('light_repair_quote',{code:small.template_code,before:small.durability,after:fixed.durability,oldFullTariff:small.equipment160?.repair_cost??recipes[small.template_code].repair_cost,quote,delta});
 // A legitimately crafted rare item may be broken and still retains its rarity.
 let valuable=after.find(i=>i.salvage_policy==='valuable'&&!i.equipped_slot)??after.find(i=>i.salvage_policy==='valuable'&&i.equipped_slot);
 assert.ok(valuable,'No real valuable item found in the natural route');
 if(valuable.equipped_slot)await post('/crafting/equip',{item_id:valuable.id,equip:false});
 const beforeValuable=await inventory(),fresh=await book();
 for(const component of [false,true]){
  const result=await rawPost('/crafting/salvage',{item_id:valuable.id,component,version:fresh.inventory_version});
  assert.equal(result.status(),409,await result.text());assert.deepEqual(rows(await inventory()),rows(beforeValuable));
  log('valuable_salvage_refused_without_confirmation',{code:valuable.template_code,rarity:valuable.display_rarity,component,status:result.status()});
 }
 await floor('izba');const snapshot=await read('/hut/snapshot');
 assert.equal(snapshot.hut.phase,'DAY','Trade natural proof requires actual game daylight');
 const offers=snapshot.hut.peddler_stock, stockBefore=snapshot.me.inventory;
 const code='riddle_iron_cleaver',offer=offers[code];assert.ok(offer&&offer.stock>0);
 const wanted={template_code:code,expected_day:snapshot.hut.day_number,expected_stock:offer.stock};
 const first=await rawPost('/hut/peddler/trade',wanted);assert.equal(first.status(),200,await first.text());
 const bought=await read('/hut/snapshot');assert.equal(bought.hut.peddler_stock[code].stock,offer.stock-1);
 const deltaTrade=diff(stockBefore,bought.me.inventory);assert.deepEqual(deltaTrade,{[code]:1,[offer.price_code]:-offer.price_qty});
 const retry=await rawPost('/hut/peddler/trade',wanted);assert.equal(retry.status(),409,await retry.text());
 const duplicate=await rawPost('/hut/peddler/trade',{...wanted,expected_stock:offer.stock-1});assert.equal(duplicate.status(),409,await duplicate.text());
 const last=await read('/hut/snapshot');assert.deepEqual(rows(last.me.inventory),rows(bought.me.inventory));assert.equal(last.hut.peddler_stock[code].stock,offer.stock-1);
 log('real_peddler_trade_and_retry',{code,delta:deltaTrade,stockBefore:offer.stock,stockAfter:offer.stock-1,stale:retry.status(),fresh_duplicate_blueprint:duplicate.status()});
}
try{
 if(process.env.SHRON_ECONOMY_FOLLOWUP==='true'){await followup();}else {
 assert.ok(main.done,'Run equipment160_natural.mjs first');
 const mire=await read('/v063/mire');assert.equal(mire.status,'complete');assert.equal(mire.trophy.status,'granted');
 await floor('izba');await rest();await floor('cellar_1');
 const start=await inventory();log('naturally_earned_stock',{stock:stock(start),gear:start.filter(x=>x.equipped_slot).map(i=>[i.template_code,i.durability,i.max_durability,i.rarity])});
 const equipped=start.find(i=>i.equipped_slot&&['ARMOR','WEAPON','TOOL'].includes(i.category));assert.ok(equipped);
 let r=await rawPost('/crafting/salvage',{item_id:equipped.id});assert.ok([400,409,403].includes(r.status()),await r.text());assert.deepEqual(rows(await inventory()),rows(start));
 log('equipped_salvage_rejected',{code:equipped.template_code,status:r.status()});
 const valuable=start.find(i=>!i.equipped_slot&&i.salvage_policy==='valuable');
 if(valuable){const b=await book();for(const component of [false,true]) {const r=await rawPost('/crafting/salvage',{item_id:valuable.id,component,version:b.inventory_version});assert.equal(r.status(),409,await r.text());assert.deepEqual(rows(await inventory()),rows(start));log('valuable_salvage_unconfirmed_rejected',{code:valuable.template_code,rarity:valuable.display_rarity,component,status:r.status()});}}else log('valuable_salvage_unconfirmed_not_sampled',{reason:'Natural route carried no spare valuable gear; checked by isolated tests separately.'});
 let repaired=false;
 for(const item of (await inventory()).filter(i=>i.equipped_slot&&i.durability<i.max_durability&&recipes[i.template_code]?.repair_cost)) {
  const before=await inventory(),b=await book();
  const quote=item.repair_cost;assert.ok(quote&&Object.keys(quote).length,'Worn item must expose actual repair quote');
  const result=await rawPost('/crafting/maintain',{item_id:item.id,version:b.inventory_version});
  if(result.status()!==200){assert.ok([400,409].includes(result.status()),await result.text());assert.deepEqual(rows(await inventory()),rows(before));continue}
  const after=await inventory(),newItem=after.find(x=>x.id===item.id);assert.ok(newItem);assert.equal(newItem.durability,newItem.max_durability);assert.equal(item.quality_score,newItem.quality_score);assert.equal(item.rarity,newItem.rarity);
  const again=await rawPost('/crafting/maintain',{item_id:item.id,version:b.inventory_version});assert.equal(again.status(),409,await again.text());assert.deepEqual(rows(await inventory()),rows(after));
  const delta=diff(before,after);assert.deepEqual(delta,Object.fromEntries(Object.entries(quote).sort(([a],[b])=>a.localeCompare(b)).map(([k,n])=>[k,-n])));
  log('real_repair_once',{code:item.template_code,durabilityBefore:item.durability,durabilityAfter:newItem.durability,quote,delta,replay:again.status()});repaired=true;break;
 }
 assert.ok(repaired,'No honestly gathered materials for any worn equipped item repair');
 const spare=await craftSpare();assert.ok(spare,'No honestly craftable extra item for salvage');
 await floor('cellar_1');const a=await inventory(), b=await book();
 const plan=b.workshop125.salvage?.[spare.id];
 const data={item_id:spare.id,component:!!plan,version:b.inventory_version};
 const [first,second]=await Promise.all([rawPost('/crafting/salvage',data),rawPost('/crafting/salvage',data)]);
 const responses=[first,second];assert.equal(responses.filter(x=>x.status()===200).length,1,`${first.status()} ${second.status()}`);
 const after=await inventory();assert.ok(!after.some(x=>x.id===spare.id));const delta=diff(a,after);assert.ok(Object.values(delta).filter(n=>n>0).reduce((x,y)=>x+y,0)<=1,JSON.stringify(delta));
 const third=await rawPost('/crafting/salvage',data);assert.notEqual(third.status(),200);assert.deepEqual(rows(await inventory()),rows(after));
 log('salvage_and_concurrent_replay',{code:spare.template_code,component:!!plan,delta,statuses:responses.map(x=>x.status()),third:third.status()});
 const other=await craftSpare();assert.ok(other,'No second honestly crafted extra item for ordinary breakdown');await floor('cellar_1');
 const ordinaryBefore=await inventory(),ordinaryBook=await book(), ordinary={item_id:other.id,component:false,version:ordinaryBook.inventory_version};
 const ordinaryResponse=await rawPost('/crafting/salvage',ordinary);assert.equal(ordinaryResponse.status(),200,await ordinaryResponse.text());
 const ordinaryAfter=await inventory();assert.ok(!ordinaryAfter.some(x=>x.id===other.id));const ordinaryDelta=diff(ordinaryBefore,ordinaryAfter);
 assert.ok(Object.values(ordinaryDelta).filter(n=>n>0).reduce((x,y)=>x+y,0)<=1,JSON.stringify(ordinaryDelta));
 const ordinaryReplay=await rawPost('/crafting/salvage',ordinary);assert.notEqual(ordinaryReplay.status(),200);assert.deepEqual(rows(await inventory()),rows(ordinaryAfter));
 log('normal_salvage_replay',{code:other.template_code,delta:ordinaryDelta,replay:ordinaryReplay.status()});
 const stockBefore=await inventory();const stale=await rawPost('/v063/mire/command',{revision:mire.revision,action:'report'});const afterMire=await read('/v063/mire');assert.equal(afterMire.trophy.status,'granted');assert.deepEqual(rows(await inventory()),rows(stockBefore));
 log('completed_story_report_replay',{status:stale.status(),trophy:afterMire.trophy.status,story:afterMire.status});
 }
} catch(e){metrics.errors.push(String(e));throw e} finally{if(output)writeFileSync(output,JSON.stringify(metrics,null,2));await api.dispose()}
