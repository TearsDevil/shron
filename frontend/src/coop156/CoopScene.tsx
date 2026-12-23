import {savedHeroPortrait180} from "../combat061/hero179dModel";
import {useEffect,useRef} from "react";
import {createPortal} from "react-dom";
import {contentAsset147} from "../art/contentAssets147";
import {useGameStore} from "../store/useGameStore";
import {residentPreset} from "../community152/presence";
import {Art157a} from "../art/Art157a";
import {GameButton, GameMedallion} from "../ui/GameUi096";
import {ArtTrailIcon as TravelIcon,TrailContour095,type TrailIconName} from "../ui/TrailIcon095";
import {commandCoop156,hideCoop156,refreshCoop156,useCoop156,type CoopAction,type CoopSession} from "./session";
import {coopChoiceArt157a,type CoopArt} from "./choiceArt157a";
import "./coopScene.css";

const terminal:Partial<Record<CoopSession["status"],string>>={
 finished:"Поход завершён",declined:"Приглашение отклонено",expired:"Время вышло",left:"Поход прерван",
};
function landscape(region:string) {
 if(/ridge|dry_highland|belltower|stone_mezha/i.test(region))return "/assets/042/bg_night_thicket.webp";
 if(/mire|marsh|swamp/i.test(region))return "/assets/042/bg_rotting_marsh.webp";
 return "/assets/042/bg_forest_camp.webp";
}
function CoopIcon({art,fallback="eye",className}:{art:CoopArt;fallback?:TrailIconName;className?:string}) {
 return <span className={className??"coop156-icon"} aria-hidden="true">{/^\d/.test(art)
  ?<Art157a name={art} fallback={<TrailContour095 name={fallback}/>}/>
  :<TravelIcon name={art as TrailIconName}/>}</span>;
}
function Portrait({preset}:{preset?:string}) {
 const asset=preset?contentAsset147(savedHeroPortrait180(preset)??("/assets/0.3.0/portraits/portrait_"+preset.slice(7,-2)+".png")):undefined;
 return <span className="coop156-portrait">
  <CoopIcon art="17_partner"/>
  {asset&&<img src={asset} width={38} height={38} alt="" onError={e=>{e.currentTarget.hidden=true}}/>}
 </span>;
}
export default function CoopScene({token,session:s}:{token:string;session:CoopSession}) {
 const dialog=useRef<HTMLDialogElement>(null);
 const busy=useCoop156(v=>v.busy), error=useCoop156(v=>v.error);
 useEffect(()=>{const node=dialog.current;if(node&&!node.open)node.showModal();return ()=>node?.close();},[]);
 const gender=s.partner.gender?.toUpperCase();
 const preset=residentPreset({appearance:{preset:s.partner.preset},gender:gender==="MALE"||gender==="FEMALE"?gender:undefined});
 const me=useGameStore(state=>state.snapshot?.me);
 const selfPreset=me?residentPreset(me):undefined;
 const inviteDeadline=s.expiresAt>0?new Date(s.expiresAt*1000).toLocaleTimeString("ru-RU",{hour:"2-digit",minute:"2-digit"}):undefined;
 const choiceIcons=coopChoiceArt157a((s.choices??[]).map(choice=>choice.label));
 const partnerIcon=!s.partner.online?"23_disconnect":s.status==="active"?(s.partnerReady?"22_ready":"21_wait"):"17_partner";
 const action=(id:CoopAction,label:string,art:CoopArt,choice?:string,fallback?:TrailIconName)=>(
   <GameButton key={choice??id} className="coop156-action" data-coop156-art={art} tone={id==="accept"?"primary":"quiet"} icon={<CoopIcon art={art} fallback={fallback}/>} data-coop156-action={id} data-coop156-choice={choice}
     disabled={busy} onClick={()=>void commandCoop156(token,s,id,choice)}><span>{label}</span></GameButton>
 );
 return createPortal(<dialog ref={dialog} className="coop156-scene" aria-label="Совместная вылазка" data-coop156-status={s.status}
  onCancel={event=>{event.preventDefault();hideCoop156();}}>
   <img className="coop156-landscape" src={contentAsset147(landscape(s.regionId))} alt="" decoding="async"/>
   <div className="coop156-wrap">
    <div className="coop156-heading"><div><small>СОВМЕСТНАЯ ВЫЛАЗКА{s.status==="active"&&<span className="coop156-stage"> · Шаг {s.stage+1}</span>}</small><h2>{s.title}</h2></div>
     <GameMedallion className="coop156-close" aria-label="Свернуть и вернуться в игру" onClick={hideCoop156} icon={<TravelIcon name="close"/>}/>
    </div>
    <aside className="coop156-party" aria-label="Напарник" data-coop156-partner-online={s.partner.online}>
     {me&&<div className="coop156-person"><Portrait preset={selfPreset}/><div><b>{me.name}</b>
      <small>{s.ready&&<CoopIcon art="22_ready" className="coop156-status-icon"/>}{s.ready?"Твой выбор готов":"Ты"}</small></div></div>}
     <div className="coop156-person"><Portrait preset={preset}/><div><b>{s.partner.name}</b><small>
      <CoopIcon art={partnerIcon} className="coop156-status-icon"/>{!s.partner.online?"Нет связи":s.status==="active"?(s.partnerReady?"Решение принято":"Выбирает действие"):"На связи"}</small></div></div>
    </aside>
    <div className="coop156-story" tabIndex={0} role="region" aria-label="На тропе">
     {s.status==="invited"&&<>
      <h3>{s.incoming?"Тебя зовут в вылазку":"Приглашение отправлено"}</h3>
      <p>{s.minutes>0&&`Около ${s.minutes} мин. · `}{s.risk}</p>
      {inviteDeadline&&<p>Ответ до {inviteDeadline} по местному времени.</p>}
      {!s.incoming&&<p>Можно свернуть окно и вернуться к игре, пока напарник решает.</p>}
     </>}
     {s.description&&<p>{s.description}</p>}
     {s.status==="active"&&(s.role||s.privateText)&&<aside className="coop156-private">
      {s.role&&<strong><CoopIcon art="20_secret" className="coop156-status-icon" fallback="note"/>{s.role}</strong>}{s.privateText&&<p>{s.privateText}</p>}
     </aside>}
     {s.receivedHint&&<p className="coop156-hint" data-coop156-received-hint role="status"><CoopIcon art="19_whisper" className="coop156-status-icon" fallback="note"/>Подсказка напарника: «{s.receivedHint}»</p>}
     {terminal[s.status]&&<><h3 data-coop156-result>{s.ending?.title??terminal[s.status]}</h3>{s.ending?.text&&<p>{s.ending.text}</p>}{s.ending?.personal&&<p className="coop156-private"><strong>Твой итог. </strong>{s.ending.personal}</p>}</>}
    </div>
    <div className="coop156-deck">
     {error&&<div className="coop156-error"><p role="alert">{error}</p><button type="button" onClick={()=>void refreshCoop156(token,true)} disabled={busy}>Сверить</button></div>}
     {s.status==="invited"&&<div className="coop156-actions">
      {s.incoming?action("accept","Принять","15_accept",undefined,"hand"):null}
      {action(s.incoming?"decline":"leave",s.incoming?"Отклонить":"Отозвать","16_decline",undefined,"back")}
     </div>}
     {s.status==="active"&&<>
      {s.ready?<p className="coop156-wait" role="status"><CoopIcon art="21_wait" className="coop156-status-icon"/>Твоё решение записано. {s.partner.online?"Ждём напарника.":"Напарник может вернуться в игру."}</p>:
        <div className="coop156-actions">{s.choices?.map((choice,i)=>action("choose",choice.label,choiceIcons[i]??"hand",choice.id,"hand"))}</div>}
      <div className="coop156-actions coop156-secondary">
       {s.hint&&action("hint","Передать подсказку","19_whisper",undefined,"note")}
       {action("leave","Выйти из вылазки","back")}
      </div>
     </>}
     {terminal[s.status]&&<GameButton className="coop156-action" onClick={hideCoop156} icon={<TravelIcon name="home"/>}>Вернуться в игру</GameButton>}
    </div>
   </div>
 </dialog>,document.body);
}
