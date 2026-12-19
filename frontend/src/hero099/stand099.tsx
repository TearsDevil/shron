import {useState} from "react";
import {createRoot} from "react-dom/client";
import {HeroRig099} from "./HeroRig099";
import Intake099,{type LocalRig099} from "./Intake099";
import {codes099,parseRig099,poses099,type Gender099,type Loadout099,type Pose099,type RigAsset099} from "./rig099";
import "./stand099.css";

const demoPresets={MALE:"preset_m_wanderer_0",FEMALE:"preset_f_scout_0"} as const;
const labels:Record<Pose099,string>={idle:"Стойка",windup:"Замах",strike:"Удар",guard:"Защита",dodge:"Уклон",consume:"Припас",hurt:"Ранение",heal:"Лечение",defeated:"Поражение"};
const svg=(w:number,h:number,paths:string)=>"data:image/svg+xml,"+encodeURIComponent(`<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}" viewBox="0 0 ${w} ${h}">${paths}</svg>`);
const fixture=(gender:Gender099):RigAsset099=>{
 const female=gender==="FEMALE",cloth=female?"#3d625c":"#514c37",skin=female?"#c79f81":"#be9976";
 const body=`<path d="M167 161 Q145 185 144 242 L149 325 141 432 132 568 171 576 197 438 207 384 220 467 218 563 258 576 268 428 248 343 259 245 244 197 214 163Z" fill="#4a3e30" stroke="#bca578" stroke-width="4"/><path d="M178 157 Q150 126 176 88 Q200 62 226 91 L234 115 251 123 234 138 218 157 215 174 181 174Z" fill="${skin}" stroke="#755441" stroke-width="4"/><path d="M172 124 Q150 109 168 85 Q194 67 223 85 L230 98 197 103 181 145 ${female?"159 201 143 182":"169 140"}Z" fill="#47342a"/><path d="M159 199 Q131 188 130 226 L106 306 Q108 328 130 331 L151 300 178 228Z M245 202 Q268 192 275 217 L294 284 Q288 307 265 304 L226 241Z" fill="${skin}" stroke="#ac8d69" stroke-width="4"/><circle cx="221" cy="111" r="3" fill="#3c372b"/>`;
 const assets:Record<string,string>={
 "body.png":svg(384,592,body),
 "clothes.png":svg(384,592,`<path d="M176 171 217 169 256 193 270 228 240 266 250 348 212 362 199 340 187 363 145 346 153 261 131 231 149 191Z" fill="${cloth}" stroke="#a49168" stroke-width="5"/><path d="M150 306 245 312 245 326 149 320Z" fill="#423022" stroke="#987049" stroke-width="4"/><path d="M163 400 148 554 M235 399 241 555" fill="none" stroke="#8b7557" stroke-width="9"/>`),
 "armor.png":svg(384,592,'<path d="M165 185 227 177 250 222 237 293 153 289 147 217Z" fill="#664831" stroke="#c6a575" stroke-width="6"/><path d="M162 210 235 220 M161 233 237 242 M160 259 234 268" stroke="#9e7750" stroke-width="5"/>'),
 "cap.png":svg(102,57,'<path d="M5 43 Q22 2 58 7 Q81 2 95 39 L91 52 10 54Z" fill="#9d7e58" stroke="#dfc192" stroke-width="4"/>'),
 "club.png":svg(68,188,'<path d="m27 185 18-99-9-24 8-54-25-5-13 57 10 20-9 101z" fill="#6e4a31" stroke="#c99d6d" stroke-width="5"/>'),
 "spear.png":svg(48,285,'<path d="M24 13v268" stroke="#bd8653" stroke-width="8"/><path d="m24 3-13 58 13 14 13-14z" fill="#9daea7" stroke="#e2ded1" stroke-width="3"/>'),
 "shield.png":svg(132,132,'<circle cx="66" cy="66" r="61" fill="#775435" stroke="#d7ae75" stroke-width="6"/><path d="M67 6v120 M10 66h112 M25 26l82 80 M27 108l79-82" stroke="#a87d4d" stroke-width="3"/><circle cx="66" cy="66" r="18" fill="#b29a72" stroke="#664531" stroke-width="5"/>'),
 "hand.png":svg(35,25,`<path d="M5 4Q13 1 32 9L29 21 9 23 2 17Z" fill="${skin}" stroke="#754e36" stroke-width="3"/>`),
 "effect.png":svg(135,148,'<path d="m62 7 11 62 51 9-51 9-11 55-11-55-41-9 41-9z" fill="#b4d9af" opacity=".75"/><circle cx="108" cy="30" r="5" fill="#e1edaf"/><circle cx="20" cy="118" r="6" fill="#cee19e"/>'),
 };
 const poseData=Object.fromEntries(poses099.map(id=>{
  const swing=id==="strike"?34:id==="windup"?-24:id==="guard"?-9:0;
  return [id,{anchors:{ground:[192,576],leftFoot:[147,574],rightFoot:[243,576],mainGrip:[278,290],offGrip:[126,310],head:[193,93],neck:[197,170],fx:[205,230]},layers:[
   {role:"body",file:"body.png",size:[384,592]}, {role:"clothes",file:"clothes.png",size:[384,592]},
   {role:"armor",file:"armor.png",size:[384,592],code:"hide_coat"},
   {role:"headwear",file:"cap.png",size:[102,57],code:"fur_cap",attach:"head",pivot:[48,39]},
   {role:"weapon",file:"club.png",size:[68,188],code:"knotted_cudgel",attach:"mainGrip",pivot:[25,134],rotation:swing-20},
   {role:"weapon",file:"spear.png",size:[48,285],code:"hunter_spear",attach:"mainGrip",pivot:[24,159],rotation:swing+26},
   {role:"shield",file:"shield.png",size:[132,132],code:"bark_buckler",attach:"offGrip",pivot:[65,65],scale:.87},
   {role:"forehand",file:"hand.png",size:[35,25],attach:"mainGrip",pivot:[17,12]},
   {role:"fx",file:"effect.png",size:[135,148],code:"heal",attach:"fx",pivot:[60,79]},
  ]}];
 }));
 return {rig:parseRig099({version:1,preset:demoPresets[gender],gender,facing:"right",canvas:[384,592],poses:poseData}),urls:assets};
};
const samples={MALE:fixture("MALE"),FEMALE:fixture("FEMALE")};
function Stand(){
 const [gender,select]=useState<Gender099>("MALE");
 const [pose,setPose]=useState<Pose099>("idle");
 const [kit,setKit]=useState<Loadout099>({MAIN_HAND:"knotted_cudgel",OFF_HAND:"bark_buckler",BODY:"hide_coat"});
 const [guides,show]=useState(true);
 const [mode,setMode]=useState<"field"|"kit">("field");
 const [imported,importArt]=useState<LocalRig099>();
 const asset=imported??samples[gender], activeGender=imported?.rig.gender??gender;
 const toggle=(s:keyof Loadout099,id:string)=>setKit(prev=>prev[s]===id?{...prev,[s]:undefined}:{...prev,[s]:id});
 // Imported items are driven by this preview's selection; no saved-game writes.
 const options=asset.rig.poses[mode==="kit"?"idle":pose]??asset.rig.poses.idle;
 const forShow=imported?Object.fromEntries(Object.entries(kit).filter(([,id])=>id&&options?.layers.some(l=>l.code===id))):kit;
 const buttons:readonly (readonly [keyof Loadout099,string,string])[]=imported?Object.entries(codes099).flatMap(([slot,codes])=>
  codes.filter(code=>options?.layers.some(l=>l.code===code)).map(code=>[slot as keyof Loadout099,code,code] as const)):
  [["MAIN_HAND","knotted_cudgel","Дубина"],["MAIN_HAND","hunter_spear","Копьё"],["OFF_HAND","bark_buckler","Щит"],
   ["BODY","hide_coat","Броня"],["HEADWEAR","fur_cap","Малахай"],["FX","heal","Эффект"]];
 return <div className="hero099-stand">
   <header><span>ТЕХНИЧЕСКАЯ МАСТЕРСКАЯ · 099</span><h1>Модульный герой</h1><p>{imported?"Локальный пакет · не утверждён для игры":"Схематические слои · не внешность игрока"}</p></header>
   <div className="hero099-tabs" aria-label="Режим просмотра">
    <button aria-pressed={mode==="field"} onClick={()=>setMode("field")}>Арена</button><button aria-pressed={mode==="kit"} onClick={()=>setMode("kit")}>Экипировка</button>
    <button aria-pressed={guides} onClick={()=>show(!guides)}>Опорные точки</button>
   </div>
   <div className="hero099-scene" data-mode={mode}>
    <HeroRig099 asset={asset} look={{preset:asset.rig.preset,gender:activeGender,loadout:forShow}} pose={mode==="kit"?"idle":pose}
     className="hero099-render" label={imported?"Локальный неутверждённый пакет":"Схематический персонаж, проверка координат"} guides={guides} immediate={!imported}/>
    <div className="hero099-legend"><small>{activeGender==="MALE"?"Мужской пресет":"Женский пресет"}</small><code>{asset.rig.preset}</code></div>
   </div>
   <div className="hero099-controls">
    <div><button disabled={!!imported} aria-pressed={gender==="MALE"} onClick={()=>select("MALE")}>Мужской</button><button disabled={!!imported} aria-pressed={gender==="FEMALE"} onClick={()=>select("FEMALE")}>Женский</button></div>
    <label>Поза <select aria-label="Поза" value={pose} onChange={e=>setPose(e.target.value as Pose099)}>
      {poses099.map(id=><option key={id} value={id}>{labels[id]}{imported&&!asset.rig.poses[id]?" · нет кадра":""}</option>)}
    </select></label>
    <div aria-label="Слои экипировки">
     {buttons.map(([slot,code,label])=><button key={code} aria-pressed={kit[slot]===code} onClick={()=>toggle(slot,code)}>{label}</button>)}
     <button onClick={()=>setKit({})}>Снять всё</button>
    </div>
   </div>
   <Intake099 onAccepted={value=>{importArt(value);setPose("idle");setKit({});}}/>
 </div>;
}
const host=document.getElementById("hero099");
if(host&&import.meta.env.DEV&&["localhost","127.0.0.1","[::1]"].includes(location.hostname))createRoot(host).render(<Stand/>);
else if(host)host.textContent="Стенд доступен только на локальной машине в режиме разработки.";
