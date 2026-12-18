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
 const {heroFrame,heroIdentity,heldWeapon,heldShield,REQUIRED_E6_POSES,selectApprovedHeroFrame}=await vite.ssrLoadModule("/src/combat061/heroArt063.ts");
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
 for(const model of ["male","female"]){
  const identity={model,weapon:"QA-axe-not-a-game-id",shield:"QA-shield-not-a-game-id"};
  const mock={...identity,direction:"right",poses:Object.fromEntries(REQUIRED_E6_POSES.map(p=>[p,
   {url:`QA-only-${model}-${p}`,width:512,height:512,ground:[250,480],scale:1}]))};
  for(const pose of REQUIRED_E6_POSES){
   assert.equal(selectApprovedHeroFrame([mock],identity,"right",pose)?.url,`QA-only-${model}-${pose}`);
   assert.equal(heroFrame(identity,"right",pose).url,neutral);
   assert.equal(selectApprovedHeroFrame([mock],{...identity,model:model==="male"?"female":"male"},"right",pose),undefined);
   for(const tweak of [{model:"neutral"},{weapon:null},{weapon:"iron_pick_axe"},{shield:null},{shield:"bark_buckler"}])
     assert.equal(selectApprovedHeroFrame([mock],{...identity,...tweak},"right",pose),undefined);
   assert.equal(selectApprovedHeroFrame([mock],identity,"left",pose),undefined);
   assert.equal(selectApprovedHeroFrame([mock,mock],identity,"right",pose),undefined);
   assert.equal(selectApprovedHeroFrame([{...mock,poses:{...mock.poses,windup:undefined}}],identity,"right",pose),undefined);
   for(const bad of [{ground:undefined},{ground:[250,700]},{scale:NaN}]){
     const invalid={...mock.poses.windup,...bad};
     assert.equal(selectApprovedHeroFrame([{...mock,poses:{...mock.poses,windup:invalid}}],identity,"right",pose),undefined);
   }
  }
 }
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
