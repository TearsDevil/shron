import {useEffect,useRef} from "react";
import {createPortal} from "react-dom";
import {contentAsset147} from "../art/contentAssets147";
import {useGameStore} from "../store/useGameStore";
import {residentPreset} from "../community152/presence";
import {TravelIcon,type TrailIconName} from "../ui/TrailIcon095";
import {commandCoop156,hideCoop156,refreshCoop156,useCoop156,type CoopAction,type CoopSession} from "./session";
import "./coopScene.css";

const terminal:Partial<Record<CoopSession["status"],string>>={
 finished:"Поход завершён",declined:"Приглашение отклонено",expired:"Время вышло",left:"Поход прерван",
};
function landscape(region:string) {
 if(/ridge|dry_highland|belltower|stone_mezha/i.test(region))return "/assets/042/bg_night_thicket.webp";
 if(/mire|marsh|swamp/i.test(region))return "/assets/042/bg_rotting_marsh.webp";
 return "/assets/042/bg_forest_camp.webp";
}
function Portrait({preset}:{preset?:string}) {
 const asset=preset?contentAsset147("/assets/0.3.0/portraits/portrait_"+preset.slice(7,-2)+".png"):undefined;
 return <span className="coop156-portrait">
  <TravelIcon name="eye"/>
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
 const action=(id:CoopAction,label:string,icon:TrailIconName,choice?:string)=>(
   <button key={choice??id} type="button" className="coop156-action" data-coop156-action={id} data-coop156-choice={choice}
     disabled={busy} onClick={()=>void commandCoop156(token,s,id,choice)}><TravelIcon name={icon}/> <span>{label}</span></button>
 );
 return createPortal(<dialog ref={dialog} className="coop156-scene" aria-label="Совместная вылазка" data-coop156-status={s.status}
  onCancel={event=>{event.preventDefault();hideCoop156();}}>
   <img className="coop156-landscape" src={contentAsset147(landscape(s.regionId))} alt="" decoding="async"/>
   <div className="coop156-wrap">
    <div className="coop156-heading"><div><small>СОВМЕСТНАЯ ВЫЛАЗКА</small><h2>{s.title}</h2></div>
     <button type="button" className="coop156-close" aria-label="Свернуть и вернуться в игру" onClick={hideCoop156}><TravelIcon name="close"/></button>
    </div>
    <aside className="coop156-party" aria-label="Напарник" data-coop156-partner-online={s.partner.online}>
     {me&&<div className="coop156-person"><Portrait preset={selfPreset}/><div><b>{me.name}</b>
      <small>{s.ready?"Твой выбор готов":"Ты"}</small></div></div>}
     <div className="coop156-person"><Portrait preset={preset}/><div><b>{s.partner.name}</b><small>
      {!s.partner.online?"Нет связи":s.status==="active"?(s.partnerReady?"Решение принято":"Выбирает действие"):"На связи"}</small></div></div>
     {s.status==="active"&&<span className="coop156-stage">Шаг {s.stage+1}</span>}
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
      {s.role&&<strong>{s.role}</strong>}{s.privateText&&<p>{s.privateText}</p>}
     </aside>}
     {s.receivedHint&&<p className="coop156-hint" data-coop156-received-hint role="status">Подсказка напарника: «{s.receivedHint}»</p>}
     {terminal[s.status]&&<><h3 data-coop156-result>{s.ending?.title??terminal[s.status]}</h3>{s.ending?.text&&<p>{s.ending.text}</p>}{s.ending?.personal&&<p className="coop156-private"><strong>Твой итог. </strong>{s.ending.personal}</p>}</>}
    </div>
    <div className="coop156-deck">
     {error&&<div className="coop156-error"><p role="alert">{error}</p><button type="button" onClick={()=>void refreshCoop156(token,true)} disabled={busy}>Сверить</button></div>}
     {s.status==="invited"&&<div className="coop156-actions">
      {s.incoming?action("accept","Принять","road"):null}
      {action(s.incoming?"decline":"leave",s.incoming?"Отклонить":"Отозвать","back")}
     </div>}
     {s.status==="active"&&<>
      {s.ready?<p className="coop156-wait" role="status">Твоё решение записано. {s.partner.online?"Ждём напарника.":"Напарник может вернуться в игру."}</p>:
        <div className="coop156-actions">{s.choices?.map(choice=>action("choose",choice.label,"road",choice.id))}</div>}
      <div className="coop156-actions coop156-secondary">
       {s.hint&&action("hint","Передать подсказку","note")}
       {action("leave","Выйти из вылазки","back")}
      </div>
     </>}
     {terminal[s.status]&&<button type="button" className="coop156-action" onClick={hideCoop156}><TravelIcon name="home"/> Вернуться в игру</button>}
    </div>
   </div>
 </dialog>,document.body);
}
