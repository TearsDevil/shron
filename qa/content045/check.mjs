import fs from "node:fs";
import assert from "node:assert/strict";

function normalize(input) {
  const {base,regions,items,routes,packs}=input;
  const unique=(rows,n)=>{
    const ids=new Set(rows.map(x=>x.id));
    if(ids.size!==n || ids.size!==rows.length || ids.has(undefined)) throw Error("Invalid IDs "+ids.size+"/"+n);
    return ids;
  };
  const regional=new Map(base.map(e=>[e.id,e])), replaced=new Set(), aliases={};
  const scenes=[],chains=[],endings=[];
  unique(base,80); unique(routes,4);
  const areas=unique(regions,8), tools=unique(items,25);
  for(const {events,mapping,stories,finals} of packs){
    const local=new Map(events.map(e=>[e.id,e]));
    for(const {old_event_id:a,new_event_id:b} of mapping){
      const e=local.get(b);
      if(!e || !regional.has(a) || replaced.has(a) || e.region_id!==regional.get(a).region_id)throw Error("Invalid mapping "+a+" "+b);
      replaced.add(a); regional.set(a,e);local.delete(b);
      if(a!==b)aliases[a]=b;
    }
    scenes.push(...local.values());chains.push(...stories);endings.push(...finals);
  }
  if(replaced.size!==72)throw Error("Template count");
  const events=[...regional.values(),...scenes].map(e=>{
    const {story_chain_id,stage_number,...rest}=e;
    return {...rest,chain_id:e.chain_id??story_chain_id??null,stage:e.stage??stage_number??null};
  });
  const ids=unique(events,155),storyIds=unique(chains,12);unique(endings,39);
  const questItems=new Set(chains.flatMap(chain=>chain.stages.flatMap(s=>s.grants_items||[])));
  const warnings=[];
  const links=new Map(events.map(e=>[e.id,e]));
  const itemAlias={
    ITM_045_WHETSTONE_OIL:"ITM_045_SMITH_PATCH_KIT",
    ITM_045_REPAIR_KIT:"ITM_045_SMITH_PATCH_KIT"
  };
  const guarded=[];
  let choices=0;
  for(const e of events){
    if(!areas.has(e.region_id)&&e.spawn_context!=="shelter_between_expeditions")warnings.push(["region",e.id,e.region_id]);
    if(!e.title||!e.description)throw Error("Empty event "+e.id);
    if(e.chain_id&&!storyIds.has(e.chain_id))warnings.push(["chain",e.id]);
    if(!e.choices.length||new Set(e.choices.map(c=>c.id)).size!==e.choices.length)warnings.push(["choices",e.id]);
    for(const rel of ["depends_on_events","linked_events"]) {
      if(!Array.isArray(e[rel]))continue;
      e[rel]=e[rel].map(id=>aliases[id]||id);
      for(const id of e[rel])if(!ids.has(id))warnings.push(["link",e.id,id]);
    }
    if(e.choices.every(c=>c.required_items?.length))guarded.push(e.id);
    for(const c of e.choices){
      choices++;
      if(c.required_items?.includes("ITM_045_WHETSTONE_OIL"))
        c.text=c.text.replace("оружейным маслом","маслом из кузнечного набора");
      if(c.required_items?.includes("ITM_045_REPAIR_KIT"))
        c.text=c.text.replace("или ремкомплектом","инструментом кузнечного набора").replace("топором инструментом","инструментом").replace("походного ремкомплекта","кузнечного набора");
      for(const field of ["required_items","consume_items"]){
        if(!c[field])continue;
        c[field]=c[field].map(key=>itemAlias[key]||key);
        for(const key of c[field])if(!tools.has(key)&&!questItems.has(key))warnings.push(["item",e.id,key]);
      }
      const sum=(c.outcomes||[]).reduce((n,o)=>n+o.probability,0);
      if(!Number.isFinite(sum)||Math.abs(1-sum)>1e-7||c.outcomes.some(o=>!(o.probability>=0&&o.probability<=1)))warnings.push(["weight",e.id,c.id]);
    }
  }
  for(const chain of chains)for(const s of chain.stages){
    s.event_ref=aliases[s.event_ref]||s.event_ref;
    if(!ids.has(s.event_ref))warnings.push(["stage",chain.id,s.event_ref]);
  }
  for(const f of endings){
    const e=links.get(f.trigger_event);
    if(!storyIds.has(f.chain_id)||!e?.choices.some(c=>c.id===f.trigger_choice))warnings.push(["ending",f.id]);
  }
  return {regions,items,routes,events,chains,endings,aliases,report:{choices,guarded,questItems:[...questItems],warnings,retained:base.filter(e=>!replaced.has(e.id)).map(e=>e.id)}};
}

const read=name=>JSON.parse(fs.readFileSync(new URL(name+".json",import.meta.url),"utf8"));
const input=read("base");
input.packs=Array.from("ABCDE",letter=>read("R1"+letter));
const result=normalize(input);
assert.deepEqual(result.report,read("report"));
assert.deepEqual(result.report.warnings,[]);
console.log(JSON.stringify(result.report,null,2));
if(process.argv[2])fs.writeFileSync(process.argv[2],JSON.stringify(result,null,2),{flag:"wx"});
