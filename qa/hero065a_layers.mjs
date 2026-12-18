import assert from "node:assert/strict";
import {createRequire} from "node:module";
import {dirname,resolve} from "node:path";
import {fileURLToPath,pathToFileURL} from "node:url";

const root=resolve(dirname(fileURLToPath(import.meta.url)),"../frontend");
const requireVite=createRequire(resolve(root,"package.json"));
const {createServer}=await import(pathToFileURL(requireVite.resolve("vite").replace(/index\.cjs$/,"dist/node/index.js")));
const vite=await createServer({root,optimizeDeps:{noDiscovery:true,include:[]},server:{middlewareMode:true,ws:false}});
try{
 const {rigPoses,currentTurnEvents,currentEnemyPose}=await vite.ssrLoadModule("/src/combat061/heroLayers.ts");
 const {heroFrame,heroIdentity,heldWeapon,heldShield}=await vite.ssrLoadModule("/src/combat061/heroArt063.ts");
 const neutral=heroFrame({model:"neutral",weapon:null,shield:null},"right","idle").url;
 for(const model of ["male","female"]){
  for(const pose of Object.keys(rigPoses)){
   const identity=heroIdentity({hero:{model},loadout:{weapon:{code:"hunter_spear"},shield:{code:"bark_buckler"}}});
   assert.equal(identity.model,model);
   const frame=heroFrame(identity,"right",pose);
   assert.equal(frame.url,neutral);
   assert.equal(heldWeapon(identity,frame)?.code,"hunter_spear");
   assert.equal(heldShield(identity,frame)?.code,"bark_buckler");
  }
 }
 const unavailable={model:"male",weapon:"iron_pick_axe",shield:"round_shield"};
 const frame=heroFrame(unavailable,"right","strike");
 assert.equal(frame.url,neutral);assert.equal(heldWeapon(unavailable,frame),undefined);assert.equal(heldShield(unavailable,frame),undefined);
 const event={id:"8:0",revision:8,type:"damage",target:"player"};
 assert.deepEqual(currentTurnEvents({revision:8,turnEvents:[event,event,{...event,id:"7:0",revision:7}]}),[event]);
 assert.deepEqual(currentTurnEvents(undefined),[]);
 for(const pose of ["attack","hurt"]){
   assert.equal(currentEnemyPose(pose,true,false),"idle");
   assert.equal(currentEnemyPose(pose,true,true),pose);
 }
 assert.equal(currentEnemyPose("defeated",false,false),"defeated");
 console.log("065A: exact gear, model preservation, fallback, current-turn dedup, reconnect pose OK");
}finally{await vite.close();}
