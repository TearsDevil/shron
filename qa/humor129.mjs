import test from "node:test";
import assert from "node:assert/strict";
import {lines} from "../frontend/src/narrative129/lines.ts";
import {draw,normalize,WINDOW_MS} from "../frontend/src/narrative129/engine.ts";
import {excursionMoment,huntMoment} from "../frontend/src/narrative129/context.ts";

const t=5_000_000;
const fixed=n=>()=>n;
const blank=()=>normalize(null,t);
const ordinary={pool:"travel_forest"};
const special={...ordinary,rare:"rare_night_path"};
const e={area:"overgrown_edge",energy:30,hp:80,bag:{}};
const event={id:"PROP_042_EVT_OE_10"};
const edge=(old,next,action="c1")=>excursionMoment({action,old,next,revision:8,maxEnergy:100});
const hunt=(status,extra={})=>({status,revision:8,applied:true,region:"ridge",...extra});

test("100 distinct, mobile-length lines in the 20/15/15/15/20/15 groups",()=>{
 const groups={travel_:20,battle_:15,loot_:15,gear_:15,rare_:15};
 for(const [prefix,count] of Object.entries(groups))
  assert.equal(Object.entries(lines).filter(([id])=>id.startsWith(prefix)).flatMap(([,a])=>a).length,count);
 assert.equal(lines.borislav.length+lines.savvana.length+lines.velta.length,20);
 const all=Object.values(lines).flat();
 assert.equal(all.length,100);
 assert.equal(new Set(all).size,100);
 assert.ok(all.every(x=>x.length>15&&x.length<=115&&x.trim()===x));
});

test("12% ordinary bets; on eligible scenes 3% rare plus 12% ordinary",()=>{
 const count=(m)=>Array.from({length:1000},(_,i)=>draw(blank(),"route:8",m,t,fixed((i+.5)/1000)).line);
 assert.equal(count(ordinary).filter(Boolean).length,120);
 const chosen=count(special);
 assert.equal(chosen.filter(x=>lines.rare_night_path.includes(x)).length,30);
 assert.equal(chosen.filter(x=>lines.travel_forest.includes(x)).length,120);
 assert.equal(count({rare:"rare_empty_return_low_energy"}).filter(Boolean).length,30);
 assert.equal(count({}).filter(Boolean).length,0);
});

test("cooldown, repeated action, recent quotes, expired cosmetic state",()=>{
 const first=draw(blank(),"a",ordinary,t,fixed(0));assert.equal(first.line,lines.travel_forest[0]);
 const during=draw(first.diary,"b",ordinary,t+WINDOW_MS-1,fixed(0));assert.equal(during.line,undefined);
 assert.equal(draw(during.diary,"b",ordinary,t+WINDOW_MS,fixed(0)).line,undefined);
 assert.equal(draw(during.diary,"a",ordinary,t+WINDOW_MS,fixed(0)).line,undefined);
 assert.equal(draw(during.diary,"c",ordinary,t+WINDOW_MS,fixed(0)).line,lines.travel_forest[1]);
 const expired=normalize(first.diary,t+46*60_000);assert.equal(expired.seen.length,0);
 assert.deepEqual(normalize({last:"bad",seen:[null,1],said:[{}]},t),blank());
});

test("retains seriousness for story, fresh danger, injuries and authored asides",()=>{
 assert.equal(edge({...e,mire:"pile"},e),undefined);
 assert.equal(edge({...e,chapter:"Сюжет",event},e),undefined);
 assert.equal(edge({...e,event:{id:"EVT_129_DEADMANS_TOLL"}},e,"aside129:choose"),undefined);
 assert.equal(edge({...e,event:{id:"PROP_042_EVT_OE_14"}},e),undefined);
 assert.equal(edge({...e,event:{id:"PROP_042_EVT_RM_04"}},{...e,bag:{bast:{qty:1}}},"c2"),undefined);
 assert.equal(edge({...e,event},{...e,hp:40}),undefined);
 assert.equal(edge(e,{...e,enemy:7},"explore"),undefined);
});

test("uses actual region, search, bag delta, break and confirmed return revision",()=>{
 const departure=edge(undefined,{...e,phase:"night"},"depart:overgrown_edge");
 assert.deepEqual(departure,{pool:"travel_forest",rare:"rare_night_path"});
 assert.equal(edge({...e,event},e)?.pool,"loot_empty");
 assert.equal(edge({...e,event},{...e,bag:{bast:{qty:1}}})?.pool,"loot_found");
 assert.equal(edge({...e,gear:[{name:"Дубина",now:2,maximum:10}]},
                   {...e,gear:[{name:"Дубина",now:0,maximum:10}]})?.pool,"gear_broken");
 const args={action:"home",old:{...e,energy:20},maxEnergy:100,revision:8};
 assert.deepEqual(excursionMoment({...args,returned:{revision:8,defeated:false,loot:[]}}),{rare:"rare_empty_return_low_energy"});
 assert.equal(excursionMoment({...args,returned:{revision:7,defeated:false,loot:[]}}),undefined);
 assert.equal(excursionMoment({...args,returned:{revision:8,defeated:false,loot:[{quantity:1}]}}),undefined);
});

test("hunt needs a fresh applied action; optional 25% win threshold and no pre-fight retreat joke",()=>{
 const active={status:"active",revision:7};
 assert.equal(huntMoment(active,hunt("victory",{applied:false})),undefined);
 assert.equal(huntMoment(active,hunt("defeat",{revision:10})),undefined);
 assert.equal(huntMoment({status:"tracks",revision:7},hunt("retreated")),undefined);
 assert.equal(huntMoment(active,hunt("retreated"))?.pool,"battle_retreat");
 assert.equal(huntMoment(active,hunt("victory",{combat:{player:{hp:25,maxHp:100}}}))?.rare,"rare_win_low_hp");
 assert.equal(huntMoment(active,hunt("victory",{combat:{player:{hp:26,maxHp:100}}}))?.rare,undefined);
 assert.equal(huntMoment(active,hunt("active",{combat:{revision:6,turnEvents:[{type:"wear",target:"item",before:1,after:0,revision:6}]}}))?.pool,"gear_broken");
 assert.equal(huntMoment({status:"idle",revision:7},hunt("tracks"))?.pool,"travel_ridge");
});
