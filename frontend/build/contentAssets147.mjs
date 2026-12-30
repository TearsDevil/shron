import {createHash} from "node:crypto";
import {existsSync,readFileSync,readdirSync,writeFileSync} from "node:fs";
import {resolve,relative} from "node:path";

const extensions="webp|png|jpe?g|svg|mp3|ogg|woff2?|json";
const pathPattern=new RegExp(String.raw`^assets/(?:[A-Za-z0-9._-]+/)*[A-Za-z0-9._-]+\.(?:${extensions})$`,"i");
const references=new RegExp(String.raw`/assets/(?:[A-Za-z0-9._-]+/)*[A-Za-z0-9._-]+\.(?:${extensions})(?![A-Za-z0-9._/-])`,"gi");

export function indexAssets147(publicDir) {
 const result={};
 function scan(dir) {
  for(const entry of readdirSync(dir,{withFileTypes:true}).sort((a,b)=>a.name.localeCompare(b.name))){
   const file=resolve(dir,entry.name), key=relative(publicDir,file).replace(/\\/g,"/");
   if(entry.isDirectory()){scan(file);continue;}
   if(!entry.isFile()||!pathPattern.test(key)||key.startsWith("assets/by-content/"))continue;
   result[key]=createHash("sha256").update(readFileSync(file)).digest("hex").slice(0,24);
  }
 }
 scan(resolve(publicDir,"assets"));
 return result;
}

export const address147=(digest,key)=>"/assets/by-content/"+digest+"/"+key;

export function contentAssets147(){
 let hashes={}, building=false, root="", edge="";
 const replace=source=>source.replace(references,(url,offset)=>{
  // Do not transform suffixes of absolute URLs, or external module references.
  if(offset>0&&/[\w/.:]/.test(source[offset-1]))return url;
  // Preserve manifest paths used as bases for relative atlas page names.
  const key=url.slice(1),hash=url.endsWith(".json")?undefined:hashes[key];
  return hash?address147(hash,key):url;
 });
 return {
  name:"shron-content-assets147",enforce:"pre",
  config(conf,{command}){
   building=command==="build"&&process.env.SHRON_CONTENT_ASSETS147!=="0";
   const project=resolve(conf.root||process.cwd());
   root=resolve(project,"src")+"/";
   if(building)hashes=indexAssets147(resolve(project,conf.publicDir||"public"));
   if(process.env.SHRON_ASSET_EDGE147){
    const target=new URL(process.env.SHRON_ASSET_EDGE147);
    if(target.protocol!=="https:"||target.username||target.password||target.origin!==target.href.slice(0,-1)||
       !/\.(?:up\.railway\.app|pages\.dev)$/.test(target.hostname))throw Error("SHRON_ASSET_EDGE147 must be a dedicated static HTTPS origin");
    edge=target.origin;
   }
   // Only runtime-built paths enter the JS lookup. Static literals are
   // already rewritten by the source transform and need no index in RAM.
   const dynamic=/^assets\/(?:0\.3\.0\/|04[12369]\/|05[1-7][0-9]?\/|059\/|071\/|art157a\/|art158\/|162-chronicle\/|160-rarity\/|160-workshop\/|live\d+\/|hero179c\/|hero179d\/|hero179r1-coat\/|hero179r1-shoes\/|hero179r1-accessories\/|(?:ridge078|world078|travel081)-private\/|shron217-private\/(?:backgrounds|props)\/|shron221-private\/backgrounds\/|shron225-private\/prologue\/|(?:art361-private|art371-private)\/[a-z_]+\.webp$|art(?:346|342)-private\/(?:scenes|npc|items|yard|furniture)\/[a-z0-9_]+\.webp$|cudgel274-private\/(?:base|bound|donor)\.webp$|banks286-private\/(?:pipe|cell|raid|river|veksha|silan|bell|blade)\.webp$|hearth276-private\/(?:post|altar|bell|steam)\.webp$|road275-private\/(?:goose|toll|bath|bannik)\.webp$|tikhovodie273-private\/(?:scenes\/(?:city_panorama|boat_route|outskirts|city_gate|flooded_street|inn|catacombs|prison|measurement_hall)|npc\/(?:measurer|boatman)|items\/tonic)\.webp$|buffy245\/(?:buffy|b2r|b3)-[0-3]\.webp$|buffy246\/(?:marineris-[0-3]|night-[0-3]|pose-[0-2]|cat-(?:angry|begging|belly-trap|fish|grooming|mouse|nav|protector|standing|stretch)|npc-(?:kuzmich|ustinya|pustodom|pelageya|savva|mouse-lawyer|luka|tikhon|ulyana)|story_buffy_(?:knife|warmer|whistle|yarn|coal|double_mitten|fur|knot|letter|mat|mitten|needle|net|safe_net|seal|service|swallow)|BUFFY_245_(?:COURT_BRIDGE_DRY|COURT_SUMMONS|FELIX_MARKET_NEUTRAL|ROOT_BEAM)|golden-thread-r2|ninth-life|sprite)\.webp$)/;
   return {define:{__SHRON_CONTENT_ASSETS147__:JSON.stringify(
    Object.fromEntries(Object.entries(hashes).filter(([name])=>dynamic.test(name))))}};

  },
  transform(code,id){
   if(!building||!id.startsWith(root)||! /\.(tsx?|jsx?|css)$/.test(id))return;
   const next=replace(code);
   if(next!==code)return {code:next,map:null};
  },
  // Vite restores processed inline styles after transformIndexHtml.
  // Patch the non-cacheable HTML after emission, never Vite-hashed chunks.
  writeBundle(output){
   if(!building||!output.dir)return;
   const file=resolve(output.dir,"index.html");
   if(existsSync(file)){
    const html=readFileSync(file,"utf8");
    const updated=replace(html);
    if(updated!==html)writeFileSync(file,updated);
   }
  },
  generateBundle(){
   if(!building)return;
   this.emitFile({type:"asset",fileName:".vite/content-assets147.json",source:JSON.stringify(hashes)});
   const worker=readFileSync(new URL("./asset-delivery147.js",import.meta.url),"utf8").replace("__SHRON_EDGE147__",edge);
   this.emitFile({type:"asset",fileName:"asset-delivery147.js",source:worker});
   const pilotNames=/^assets\/(?:world078-private\/world_map_base|travel081-private\/travel_(?:forest_edge|gatekeeper_approach|ridge_belltower|ridge_foot|ridge_wind|swamp_depths|swamp_path))\.webp$/;
   const pilotPaths=Object.entries(hashes).filter(([key])=>pilotNames.test(key))
    .map(([key,digest])=>address147(digest,key));
   const pilot=readFileSync(new URL("./asset-pilot150.js",import.meta.url),"utf8")
    .replace("__SHRON_PILOT_PATHS150__",JSON.stringify(pilotPaths));
   this.emitFile({type:"asset",fileName:"asset-pilot150.js",source:pilot});
   if(edge)this.emitFile({type:"asset",fileName:".vite/asset-edge147",source:"on"});
  },
 };
}
