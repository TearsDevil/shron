import test from "node:test";
import a from "node:assert/strict";
import {readFileSync} from "node:fs";
import {eventDetails144,items144,replies144} from "../frontend/src/narrative129/content144.ts";
import {draw,normalize,WINDOW_MS} from "../frontend/src/narrative129/engine.ts";
import {eventFlavor144,itemFlavor144} from "../frontend/src/narrative129/reading144.ts";

const read=p=>readFileSync(new URL("../"+p,import.meta.url),"utf8");
const data=p=>JSON.parse(read("game_data/"+p+".json"));
const rows=[...Object.values(replies144).flat(),...Object.values(items144),...Object.values(eventDetails144).flatMap(x=>x.lines)];
const t=5_000_000;
const blank=()=>normalize(null,t);
const fixed=n=>()=>n;
const script=(...rolls)=>()=>rolls.shift();

test("88 reviewed units have unique source IDs, short text, no gameplay fields",()=>{
 a.equal(rows.length,88);a.equal(new Set(rows.map(r=>r.id)).size,rows.length);
 a.deepEqual(rows.reduce((acc,{id})=>{const group=id.split("_")[1];acc[group]=(acc[group]??0)+1;return acc;},{}),
  {HB:29,DR:6,CF:8,NPC:7,ID:13,GE:10,DN:10,TE:3,AU:2});
 for(const r of rows){
  a.match(r.id,/^DH058_[A-Z]+_\d{3}$/);
  a.deepEqual(Object.keys(r).sort(),["id","text"]);
  a.ok(r.text.length>=15&&r.text.length<=135&&r.text.trim()===r.text);
 }
});

test("lore only resolves real item/event IDs, not spoofed labels or prototype keys",()=>{
 const items=new Set([...Object.keys(data("materials_genes").materials),...Object.keys(data("workshop_043").recipes),
  ...[...read("backend/app/domains/world/hunt_trophies088.py").matchAll(/Trophy\("(hunt_trophy_[a-z_]+)"/g)].map(x=>x[1])]);
 for(const id of Object.keys(items144))a.ok(items.has(id),id);
 const events=new Set([...data("survival_042").events.map(x=>x.id),...data("expeditions_045").events.map(x=>x.id),
  ...data("road_asides_129").map(s=>"EVT_129_"+s.id.toUpperCase())]);
 for(const id of Object.keys(eventDetails144))a.ok(events.has(id),id);
 for(const id of ["toString","__proto__","Пучок лыка","DH058_TE_042","EVT_129_UNKNOWN"]){
  a.equal(itemFlavor144(id),undefined);a.equal(eventFlavor144(id),undefined);
 }
});

test("one 6% roll on intentional event reading, no reopen roll and shared cooldown",()=>{
 const detail={detail144:"PROP_042_EVT_BG_02"};
 a.equal(Array.from({length:1000},(_,i)=>draw(blank(),"read",detail,t,fixed((i+.5)/1000)).line).filter(Boolean).length,60);
 const first=draw(blank(),"read",detail,t,fixed(0));a.equal(first.line,eventDetails144[detail.detail144].lines[0].text);
 a.equal(draw(first.diary,"read",detail,t+WINDOW_MS,fixed(0)).line,undefined);
 a.equal(draw(first.diary,"other",{pool:"battle_defeat"},t+1000,fixed(0)).line,undefined);
 const later=draw(first.diary,"new-event",detail,t+WINDOW_MS,fixed(0));
 a.equal(later.line,eventDetails144[detail.detail144].lines[1].text);
 const missed=draw(blank(),"missed",detail,t,fixed(.9));a.equal(missed.line,undefined);
 a.equal(draw(missed.diary,"missed",detail,t+100,fixed(0)).line,undefined);
});

test("new travel and battle lines can appear at the unchanged rate and keep stable source IDs",()=>{
 const m={pool:"travel_forest"};
 const first=draw(blank(),"step",m,t,script(0,.99));
 a.equal(first.line,replies144.travel_forest.at(-1).text);
 a.equal(first.diary.said[0].id,replies144.travel_forest.at(-1).id);
 const after=draw(first.diary,"next",m,t+WINDOW_MS,script(0,.99));
 a.notEqual(after.line,first.line);
 a.equal(draw(blank(),"defeat",{pool:"battle_defeat"},t,script(.12,.99)).line,undefined);
 a.equal(draw(blank(),"defeat",{pool:"battle_defeat"},t,script(.11,.99)).line,replies144.battle_defeat.at(-1).text);
});

test("craft success, failure and actual loss have separate banks",()=>{
 const set=bank=>new Set(Array.from({length:5},(_,i)=>draw(blank(),"receipt",{pool:bank},t,script(.02,(i+.5)/5)).line));
 const intact=set("gear_failed"),lost=set("gear_failed_loss");
 a.ok([...intact].every(s=>replies144.gear_failed.some(x=>x.text===s)));
 a.ok([...lost].every(s=>replies144.gear_failed_loss.some(x=>x.text===s)));
 a.equal([...intact].some(s=>lost.has(s)),false);
});
