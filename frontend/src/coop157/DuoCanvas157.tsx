import {useEffect,useRef} from "react";
import {awaitCombatForeground138,combatFrameBudget138,shedCombat138,useLightCombat138} from "../combat061/combatBudget138";
import {loadBattleRenderer} from "../combat061/rendererWarmup";
import {sceneTextures136} from "../combat061/sceneTextures136";
import {acquirePixiLifecycle136} from "../combat061/pixiLifecycle136";
import {destroyPixiScene139} from "../game/destroyPixiScene139";
import {subscribeForeground136,isForeground136} from "../lifecycle/foreground136";
import {buildLiving117,paintLiving117} from "../combat061/living117";
import {leshyArt179,leshyProfile179,leshyReply179,leshyRate179,freshLeshyRound179} from "../combat061/leshy179";
import {rigModel179d} from "../combat061/hero179d";
import {leshyComposition179} from "../combat061/leshyComposition179";
import {gateRate140,phase140,type GateClip140} from "../combat061/gatekeeper140";
import {outfit118,loadWardrobe118,loadProps118,paint118} from "../combat061/equipment118";
import type {CoopSession,Hero} from "./session";
const lookFor=(h:Hero)=>{
 const a=h.art;if(!a||!/^(male|female)$/.test(a.model??""))return null;
 const weapon=a.weapon?.condition?a.weapon.code:null,shield=a.shield?.condition?a.shield.code:null;
 return outfit118({model:a.model==="female"?"female":"male",preset:a.preset,weapon,shield},{
  loadout:{weapon:a.weapon,shield:a.shield,armor:a.armor??[]},
  player:{condition:{weapon:a.weapon?.condition??null,armor:null}}
 } as Parameters<typeof outfit118>[1]);
};
export function DuoCanvas157({session,onReady}:{session:CoopSession;onReady:(value:number)=>void}){
 const host=useRef<HTMLDivElement>(null),current=useRef(session);current.current=session;
 const light=useLightCombat138();
 const key=session.heroes.map(h=>JSON.stringify(h.art??{})).join(":");
 useEffect(()=>{
 let closed=false;
 const lifetime=new AbortController();
 const root=host.current;
 onReady(0);
 const leshy=session.foe===leshyProfile179;
 if(!root||light||session.status==="invited"||leshy&&!leshyArt179)return;
 let dispose=()=>{};
 void (async()=>{
 if(!await awaitCombatForeground138(lifetime.signal))return;
 const p=await loadBattleRenderer();if(closed)return;
 const owned=sceneTextures136(p), load=async(u:string,sha256?:string)=>await awaitCombatForeground138(lifetime.signal)?owned.load(u,sha256):null;
 dispose=()=>owned.close();
 const foe=leshy?leshyProfile179:session.foe==="story_gatekeeper"?"gatekeeper":"bog_wraith";
 const [pack,actors]=await Promise.all([buildLiving117(p,load,"foe",foe,lifetime.signal),
 Promise.all(current.current.heroes.map(async h=>{
  // Keep the already accepted exact 126 scout base rig when 118 verifies
  // the real weapon/shield and no incompatible fitted body/boots. Generic
  // male D6 is not registered to a saved profession identity. Full kits
  // and any other appearance use the exact static body/reference instead.
  if((!leshy||leshyArt179)&&h.renderKit&&rigModel179d(h.art?.model,h.art?.preset))return null; // 179D canvas owns this exact identity; no duplicate 126 textures.
  const exactScout=h.art?.model==="female"&&h.art.preset==="preset_f_scout_0";
  const look=leshy&&!exactScout?null:lookFor(h);if(!look)return null;
  const [wardrobe,props]=await Promise.all([loadWardrobe118(p,load,look),loadProps118(look,load)]);
  return wardrobe&&props?{look,wardrobe,props}:null;
 }))]);
 if(!pack||closed||!await awaitCombatForeground138(lifetime.signal)){owned.close();if(!closed&&leshy)onReady(-1);return;}
 const app=new p.Application(),releaseClock=acquirePixiLifecycle136(p.Ticker);
 try{await app.init({resizeTo:root,backgroundAlpha:0,autoStart:false,autoDensity:true,resolution:Math.min(devicePixelRatio||1,1.5),preference:["canvas"]});}
 catch(e){try{destroyPixiScene139(app)}finally{releaseClock()}throw e}
 if(closed){try{destroyPixiScene139(app)}finally{releaseClock();}return;}
 root.append(app.canvas);const budget=combatFrameBudget138();
 let ready=false,round=current.current.round,began=performance.now(),fresh=false;
 let previous=current.current, consumed=previous;
 const visibility=()=>{
  previous=consumed=current.current;round=previous.round;fresh=false;began=performance.now();
  if(isForeground136())app.start();else{budget.pause();app.stop();}
 };
 const unsub=subscribeForeground136(visibility);
 dispose=()=>{owned.stopLoading();unsub();try{destroyPixiScene139(app)}finally{owned.close();releaseClock()}};
 const enemies=new p.Sprite(p.Texture.EMPTY);
 const layers=actors.map(()=>({body:new p.Sprite(p.Texture.EMPTY),weapon:new p.Sprite(p.Texture.EMPTY),shield:new p.Sprite(p.Texture.EMPTY),hand:new p.Sprite(p.Texture.EMPTY)}));
 const heroShadows=actors.map(actor=>leshy&&actor?new p.Graphics().ellipse(0,0,1,.20).fill({color:0x15180d,alpha:.57}):null);
 for(const shadow of heroShadows)if(shadow)app.stage.addChild(shadow);
 for(const a of layers)app.stage.addChild(a.body,a.shield,a.weapon,a.hand);
 const bossShadow=leshy?new p.Graphics().ellipse(0,0,1,.20).fill({color:0x15180d,alpha:.57}):null;
 if(bossShadow)app.stage.addChild(bossShadow);
 app.stage.addChild(enemies);
 app.ticker.maxFPS=30;
 app.ticker.add(()=>{
  if(closed||!isForeground136()||!root.clientWidth||!root.clientHeight)return;
  const t=performance.now(),s=current.current;
  if(budget.frame(t)){shedCombat138();return;}
  if(s.round!==round){round=s.round;began=t;fresh=freshLeshyRound179(previous,s);consumed=previous;}
  previous=s;
  const ms=t-began,w=root.clientWidth,h=root.clientHeight;
  const composition=leshy?leshyComposition179(w,h,pack.leshyExtent,true):undefined;
  const floor=composition?.floor??h*.76,bossX=composition?.bossX??w*.73;
  const defaultHeroScale=Math.min(w/565,h/410,.94);
  const foeScale=composition?.bossScale??Math.min(w/595,h/490,.94);
  const ev=fresh&&ms<(leshy?7000:950)?s.events??[]:[];
  const phase=phase140(s.phase), previousPhase=phase140(consumed.phase);
  const variant=(base:"idle"|"ready"|"incoming"|"heavy"|"guard",n:1|2|3):GateClip140=>
   foe!=="gatekeeper"||n===1?base:`${base}${n}`;
  const reply=ev.some(e=>(e.type==="hurt"||leshy&&e.type==="root")&&e.actor==="enemy");
  const replyClip=leshy?leshyReply179(consumed.intent):variant(consumed.intent==="heavy"?"heavy":"incoming",previousPhase);
  const rate=leshy?leshyRate179:gateRate140;
  const replyMs=reply?(pack[replyClip]?.duration??1.4)*1000/rate:0;
  const mark=(pack[replyClip]?.impact??.73)*1000/rate;
  // 157 resolves the enemy's move first, followed by attacks from standing
  // heroes. Animate that already confirmed result; reloaded turns never replay.
  const swingMs=reply?(leshy?Math.max(replyMs*.84,mark+90):replyMs*.84):0, struck=ev.some(e=>e.type==="damage"&&e.target==="enemy");
  actors.forEach((a,i)=>{
   if(!a)return;
   const hero=s.heroes[i];if(!hero)return;
   const layer=layers[i],shadow=heroShadows[i];
   if(hero.retreated){layer.body.visible=layer.shield.visible=layer.weapon.visible=layer.hand.visible=false;if(shadow)shadow.visible=false;return;}
   const idle=a.wardrobe[a.look.family+"-idle"]??a.wardrobe["blunt-idle"];
   const heroScale=composition?composition.heroHeight*.8/Math.max(1,idle.frames[0].body.texture.height):defaultHeroScale;
   const stance=ev.find(e=>e.actor===i&&["attack","defend","aid","cover","distract","free","retreat"].includes(e.type))?.type;
   const hit=ev.some(e=>e.type==="hurt"&&e.target===i);
   const falling=hero.defeated||hero.down;
   const interrupted=leshy&&ev.some(e=>e.type==="stagger"&&e.target===i);
   const attacking=stance==="attack"&&ms>=swingMs&&!interrupted;
   const pose=falling?(hit&&ms<mark?"idle":"fall"):attacking?"attack":stance==="aid"?"consume":
     hit&&ms>=mark&&(!leshy||ms-mark<400)?"hurt":stance==="defend"||stance==="cover"||stance==="distract"||stance==="free"||leshy&&hero.rooted?"guard":"idle";
   const age=pose==="attack"?Math.max(0,ms-swingMs):(pose==="hurt"||pose==="fall")&&hit?Math.max(0,ms-mark):ms;
   // Layout anchors are the centres of authored sprites, rather than the
   // centre of the 900px atlas coordinates. Keep the first fall in frame.
   const fallMargin=i===0&&falling?Math.min(1,age/320)*heroScale*48:0;
   const heroAnchor=a.look.model==="female"?452:464;
   const x=(composition?.heroXs[i]??w*(.19+.23*i))+fallMargin, y=composition?floor:floor+i*11;
   paint118(layer,a.wardrobe,a.look,a.props,pose,age,x-heroAnchor*heroScale,y-591*heroScale,heroScale,false);
   if(shadow&&composition){shadow.position.set(x,y+1);shadow.scale.set(composition.heroHeight*.17);shadow.visible=true;}
  });
  const impact=swingMs+(leshy||s.heroes.some(h=>h.renderKit&&rigModel179d(h.art?.model,h.art?.preset))?190:150);
  const transition=leshy&&fresh&&s.phase!==consumed.phase;
  const stunned=leshy&&consumed.intent==="leshy_support"&&ev.some(e=>e.type==="opening"&&e.target==="enemy");
  const clip=s.status==="victory"&&(!fresh||ms>=impact)?"fall":
   reply&&ms<replyMs?replyClip:struck&&ms>=impact&&ms<impact+220?"hurt":
   transition&&ms>=impact+220&&ms<impact+220+(pack.phase_transition?.duration??1)*1000/rate?"phase_transition":
   stunned&&ms>=impact+220&&ms<impact+220+(pack.stagger?.duration??1)*1000/rate?"stagger":
   leshy?(s.intent==="leshy_support"?"guard":s.intent==="rest"?"idle":"telegraph"):variant(s.intent==="heavy"?"ready":s.intent==="brace"&&foe==="gatekeeper"?"guard":"idle",phase);
  const clipMs=leshy&&clip==="fall"&&!fresh?(pack.fall?.duration??1)*1000/rate:fresh&&(clip==="hurt"||clip==="fall")?Math.max(0,ms-impact):clip==="phase_transition"||clip==="stagger"?Math.max(0,ms-impact-220):ms;
  // Atlas idle centre is around x619 (Gatekeeper) / x580 (Bog Wraith).
  // Their widest attacks and the Gatekeeper's fall fit inside this margin.
  paintLiving117(enemies,pack,clip,clipMs,bossX-(leshy?pack.leshyGround![0]:foe==="gatekeeper"?618:578)*foeScale,floor-(leshy?pack.leshyGround![1]:582)*foeScale,foeScale,false);
  if(leshy){
   app.canvas.dataset.leshyClip=clip;
   app.canvas.dataset.leshyHeroArt=actors.some(Boolean)?"exact-scout-base-and-separate":"separate";
   app.canvas.dataset.leshyHeroRigPresets=actors.map(a=>a?.look.preset??"").join(",");
   if(bossShadow&&composition){bossShadow.position.set(bossX,floor+1);bossShadow.scale.set(composition.bossHeight*.25);}
  }
  if(!ready){ready=true;onReady(1|actors.reduce((bits,a,i)=>a?bits|(2<<i):bits,0));}
  if(leshy&&s.status==="victory"&&clip==="fall"&&clipMs>=(pack.fall?.duration??1)*1000/rate)app.stop();
 });
 visibility();
 })().catch(()=>{dispose();dispose=()=>{};if(!closed)onReady(leshy?-1:0);});
 return ()=>{closed=true;lifetime.abort();dispose()};
 },[key,light,session.foe,session.id,session.status==="invited"]);
 return <div ref={host} className="duo157-canvas" data-coop157-canvas aria-hidden="true"/>;
}
