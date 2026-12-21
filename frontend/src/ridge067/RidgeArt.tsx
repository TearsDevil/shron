import {isRidgeLive134} from "./border134";
import {RidgeAtlasActor134} from "./WolfActor133";
import type {WolfCue133} from "./wolf133";
import {useState,type CSSProperties} from "react";
import manifest from "./art/manifest.json";
import p2 from "./art/manifest-p2.json";
import terrain from "./art/ridge_terrain_main.webp";
import belfry from "./art/ridge_belfry_front.webp";
import boss from "./art/ridge_boss_phase01.webp";
import bossPhase2 from "./art/ridge_boss_phase02.webp";
import defeated from "./art/ridge_boss_defeated.webp";
import portrait from "./art/ridge_boss_portrait.webp";
import wolf from "./art/ridge_foe_wolf.webp";
import raven from "./art/ridge_foe_raven.webp";
import guard from "./art/ridge_foe_stone_guard.webp";
import wanderer from "./art/ridge_foe_frost_wanderer.webp";
import watchman from "./art/ridge_foe_lost_sentinel.webp";
import marker from "./art/ridge_marker_true_a.webp";
import wall from "./art/ridge_shelter_wall.webp";
import trophy from "./art/ridge_trophy_clapper.webp";
import wind from "./art/ridge_fx_wind_v2.webp";
import map from "./art/ridge_map_plate_v2.webp";

const sprites={ridge_belfry_front:belfry,ridge_boss_phase01:boss,ridge_boss_phase02:bossPhase2,
 ridge_boss_defeated:defeated,ridge_foe_wolf:wolf,ridge_foe_raven:raven,ridge_foe_stone_guard:guard,
 ridge_foe_frost_wanderer:wanderer,ridge_foe_lost_sentinel:watchman,ridge_marker_true_a:marker,
 ridge_shelter_wall:wall,ridge_trophy_clapper:trophy};
type Sprite=keyof typeof sprites;
const frames={...manifest,...p2};
const enemyArt={
 slope_wolf:["ridge_foe_wolf","wolf"],bell_raven:["ridge_foe_raven","raven"],
 boundary_guard:["ridge_foe_stone_guard","foe"],frost_wanderer:["ridge_foe_frost_wanderer","foe"],
 lost_watchman:["ridge_foe_lost_sentinel","foe"],
} satisfies Record<string,[Sprite,string]>;

function Figure({code,name,showFailure=false}:{code:Sprite;name:string;showFailure?:boolean}){
 const frame=frames[code], [w,h]=frame.runtimeSize, [x,y]=frame.anchorPx!;
 const style={"--anchor-x":`${x/w*100}%`,"--anchor-y":`${y/h*100}%`} as CSSProperties;
 const [failed,setFailed]=useState(false);
 if(failed)return showFailure?<i className="ridge-arena-unknown">◇</i>:null;
 return <img className={`ridge-sprite ridge-sprite-${name}`} src={sprites[code]} width={w} height={h}
  style={style} onError={()=>setFailed(true)} alt="" decoding="async" loading="lazy"/>;
}
export function RidgeTerrain({step,enemy,sheltered,strongWind=false,wolfCue,wolfFallen=false,bossStage=false}:{step:string;enemy?:{id:string;phase?:{number:number};intent?:{id?:string}};sheltered?:boolean;strongWind?:boolean;wolfCue?:WolfCue133;wolfFallen?:boolean;bossStage?:boolean}){
 if(!enemy&&!["ascent","markers","witness","watch","tower","tower_prep","decision","return"].includes(step))return null;
 const tower=["tower","tower_prep","decision"].includes(step)||enemy?.id==="deaf_bellringer";
 // Phase III retains the visually accepted second pose; the authoritative
 // phase label and behaviour remain III. The mismatched input isn't shipped.
 const current: [Sprite,string]|undefined=bossStage?undefined:step==="decision"?["ridge_boss_defeated","boss"]:
  enemy?.id==="deaf_bellringer"?[enemy.phase?.number===1?"ridge_boss_phase01":"ridge_boss_phase02","boss"]:
  enemy?enemyArt[enemy.id as keyof typeof enemyArt]:undefined;
 return <div className={`ridge-art ${enemy||step==="decision"?"ridge-arena":""}`} aria-hidden="true">
   <img className="ridge-terrain" src={terrain} width={1024} height={768} alt="" decoding="async" loading="lazy"/>
   {tower&&<Figure code="ridge_belfry_front" name="tower"/>}
   {(sheltered||step==="watch")&&<Figure code="ridge_shelter_wall" name="wall"/>}
   {step==="markers"&&<Figure code="ridge_marker_true_a" name="marker"/>}
   {step==="tower_prep"&&<img className="ridge-portrait-p2" src={portrait} width={84} height={84} alt="" decoding="async" loading="lazy"/>}
   {strongWind&&<img className="ridge-fx-wind" src={wind} width={512} height={256} alt="" decoding="async" loading="lazy"/>}
   {step==="battle"&&current&&isRidgeLive134(enemy?.id)
    ?<RidgeAtlasActor134 key={enemy.id} profile={enemy.id} cue={wolfCue} intent={enemy.intent?.id} fallen={wolfFallen} fallback={<Figure code={current[0]} name={current[1]} showFailure/>}/>
    :current?<Figure key={current[0]} code={current[0]} name={current[1]} showFailure={!!enemy}/>:enemy&&!bossStage&&<i className="ridge-arena-unknown">◇</i>}
 </div>;
}
export function RidgeTrophy(){return <img className="ridge-trophy-icon" src={trophy} width={48} height={48} alt="" decoding="async" loading="lazy"/>}
const mapSpots=[
 [130,940,"Вход"],[400,720,"Серпантин"],[420,470,"Вешки"],
 [640,450,"Дозор"],[530,240,"Звонница"],[220,820,"Обратная тропа"],
] as const;
export function RidgeMapPlate({current}:{current:number}){
 const [failed,setFailed]=useState(false);
 const here=mapSpots[current]??mapSpots[0];
 return failed?<p role="status">Иллюстрация недоступна. Схема пути остаётся выше.</p>:<figure className="ridge-map-plate">
   <div className="ridge-map-original">
    <img src={map} alt="Иллюстрированный план: вход внизу, тропа под склоном, дозор на правом уступе и Звонница наверху."
     onError={()=>setFailed(true)} decoding="async" loading="lazy"/>
    <svg viewBox="0 0 1000 1000" preserveAspectRatio="none" role="img" aria-label={"На карте: "+here[2]}>
     <path d="M130 940 Q160 855 220 820 L400 720 L450 640 L330 530 L420 470 L290 380 L450 330 L530 240 M450 640 L640 450"
      className="ridge-map-marked-trail"/>
     {mapSpots.map(([x,y,name],i)=><circle cx={x} cy={y} r={i===current?19:10} key={name}
       className={i===current?"current":""} aria-label={name}/>)}
    </svg>
   </div>
   <figcaption>{here[2]} · текущая точка на рисунке. От дозора путь возвращается к развилке.</figcaption>
 </figure>;
}
