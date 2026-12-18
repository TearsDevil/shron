import type {CSSProperties} from "react";
import manifest from "./art/manifest.json";
import terrain from "./art/ridge_terrain_main.webp";
import belfry from "./art/ridge_belfry_front.webp";
import boss from "./art/ridge_boss_phase01.webp";
import wolf from "./art/ridge_foe_wolf.webp";
import marker from "./art/ridge_marker_true_a.webp";
import wall from "./art/ridge_shelter_wall.webp";
import trophy from "./art/ridge_trophy_clapper.webp";

const sprites={ridge_belfry_front:belfry,ridge_boss_phase01:boss,ridge_foe_wolf:wolf,ridge_marker_true_a:marker,ridge_shelter_wall:wall,ridge_trophy_clapper:trophy};
type Sprite=keyof typeof sprites;

function Figure({code,name}:{code:Sprite;name:string}){
 const frame=manifest[code], [w,h]=frame.runtimeSize, [x,y]=frame.anchorPx!;
 const style={"--anchor-x":`${x/w*100}%`,"--anchor-y":`${y/h*100}%`} as CSSProperties;
 return <img className={`ridge-sprite ridge-sprite-${name}`} src={sprites[code]} width={w} height={h}
  style={style} alt="" decoding="async" loading="lazy"/>;
}
export function RidgeTerrain({step,enemy,sheltered}:{step:string;enemy?:{id:string;phase?:{number:number}};sheltered?:boolean}){
 if(!enemy&&!["ascent","markers","witness","watch","tower","tower_prep","decision","return"].includes(step))return null;
 const tower=["tower","tower_prep","decision"].includes(step)||enemy?.id==="deaf_bellringer";
 const sprite=enemy?.id==="slope_wolf"?"ridge_foe_wolf":enemy?.id==="deaf_bellringer"&&enemy.phase?.number===1?"ridge_boss_phase01":null;
 return <div className={`ridge-art ${enemy?"ridge-arena":""}`} aria-hidden="true">
   <img className="ridge-terrain" src={terrain} width={1024} height={768} alt="" decoding="async" loading="lazy"/>
   {tower&&<Figure code="ridge_belfry_front" name="tower"/>}
   {(sheltered||step==="watch")&&<Figure code="ridge_shelter_wall" name="wall"/>}
   {step==="markers"&&<Figure code="ridge_marker_true_a" name="marker"/>}
   {sprite?<Figure code={sprite} name={sprite==="ridge_boss_phase01"?"boss":"wolf"}/>:enemy&&<i className="ridge-arena-unknown">◇</i>}
 </div>;
}
export function RidgeTrophy(){return <img className="ridge-trophy-icon" src={trophy} width={48} height={48} alt="" decoding="async" loading="lazy"/>}
