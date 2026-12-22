import {useEffect,useRef} from "react";
import {awaitCombatForeground138,combatFrameBudget138,shedCombat138,useLightCombat138} from "../combat061/combatBudget138";
import {loadBattleRenderer} from "../combat061/rendererWarmup";
import {sceneTextures136} from "../combat061/sceneTextures136";
import {acquirePixiLifecycle136} from "../combat061/pixiLifecycle136";
import {destroyPixiScene139} from "../game/destroyPixiScene139";
import {subscribeForeground136,isForeground136} from "../lifecycle/foreground136";
import {buildLiving117,paintLiving117} from "../combat061/living117";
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
 if(!root||light||session.status==="invited")return;
 let dispose=()=>{};
 void (async()=>{
 if(!await awaitCombatForeground138(lifetime.signal))return;
 const p=await loadBattleRenderer();if(closed)return;
 const owned=sceneTextures136(p), load=async(u:string)=>await awaitCombatForeground138(lifetime.signal)?owned.load(u):null;
 dispose=()=>owned.close();
 const foe=session.foe==="story_gatekeeper"?"gatekeeper":"bog_wraith";
 const [pack,actors]=await Promise.all([buildLiving117(p,load,"foe",foe,lifetime.signal),
 Promise.all(current.current.heroes.map(async h=>{
  const look=lookFor(h);if(!look)return null;
  const [wardrobe,props]=await Promise.all([loadWardrobe118(p,load,look),loadProps118(look,load)]);
  return wardrobe&&props?{look,wardrobe,props}:null;
 }))]);
 if(!pack||closed||!await awaitCombatForeground138(lifetime.signal))return;
 const app=new p.Application(),releaseClock=acquirePixiLifecycle136(p.Ticker);
 try{await app.init({resizeTo:root,backgroundAlpha:0,autoStart:false,autoDensity:true,resolution:Math.min(devicePixelRatio||1,1.5),preference:["canvas"]});}
 catch(e){try{destroyPixiScene139(app)}finally{releaseClock()}throw e}
 if(closed){try{destroyPixiScene139(app)}finally{releaseClock();}return;}
 root.append(app.canvas);const budget=combatFrameBudget138();
 const visibility=()=>{if(isForeground136())app.start();else{budget.pause();app.stop();}};
 const unsub=subscribeForeground136(visibility);
 dispose=()=>{owned.stopLoading();unsub();try{destroyPixiScene139(app)}finally{owned.close();releaseClock()}};
 const enemies=new p.Sprite(p.Texture.EMPTY);
 const layers=actors.map(()=>({body:new p.Sprite(p.Texture.EMPTY),weapon:new p.Sprite(p.Texture.EMPTY),shield:new p.Sprite(p.Texture.EMPTY),hand:new p.Sprite(p.Texture.EMPTY)}));
 for(const a of layers)app.stage.addChild(a.body,a.shield,a.weapon,a.hand);
 app.stage.addChild(enemies);
 let ready=false, round=current.current.round, began=performance.now(), fresh=false;
 app.ticker.maxFPS=30;
 app.ticker.add(()=>{
  if(closed||!isForeground136()||!root.clientWidth||!root.clientHeight)return;
  const t=performance.now(),s=current.current;
  if(budget.frame(t)){shedCombat138();return;}
  if(s.round!==round){round=s.round;began=t;fresh=true;}
  const ms=t-began,w=root.clientWidth,h=root.clientHeight,k=Math.min(w/900,h/460,.84), floor=h*.79;
  const ev=fresh&&ms<850?s.events??[]:[];
  actors.forEach((a,i)=>{
   if(!a)return;
   const hero=s.heroes[i], stance=ev.find(e=>e.actor===i&&["attack","defend","aid","cover","distract","retreat"].includes(e.type))?.type;
   const pose=hero.defeated||hero.down?"fall":ev.some(e=>e.type==="hurt"&&e.target===i)?"hurt":
     stance==="attack"||stance==="distract"?"attack":stance==="aid"?"consume":stance?"guard":"idle";
   const x=w*(.19+.23*i), y=floor+i*14;
   paint118(layers[i],a.wardrobe,a.look,a.props,pose,ms,x-450*k,y-591*k,k,false);
  });
  const reply=ev.some(e=>e.type==="hurt"&&e.actor==="enemy");
  const clip=s.status==="victory"?"fall":reply?"incoming":ev.some(e=>e.type==="damage"&&e.target==="enemy")?"hurt":s.intent==="heavy"?"ready":"idle";
  const n=s.phase===2||s.phase===3?s.phase:1;
  const phased=foe==="gatekeeper"&&n!==1&&["idle","ready","incoming"].includes(clip)?`${clip}${n}` as "idle2"|"idle3":clip;
  paintLiving117(enemies,pack,phased,ms,w*.75-450*k,floor-591*k,k,false);
  if(!ready){ready=true;onReady(1|actors.reduce((bits,a,i)=>a?bits|(2<<i):bits,0));}
 });
 visibility();
 })().catch(()=>{dispose();dispose=()=>{};if(!closed)onReady(0);});
 return ()=>{closed=true;lifetime.abort();dispose()};
 },[key,light,session.id,session.status==="invited"]);
 return <div ref={host} className="duo157-canvas" data-coop157-canvas aria-hidden="true"/>;
}
