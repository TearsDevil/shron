import {useEffect,useState} from "react";
import {ResidentProfile} from "../community152/ResidentProfile";
import {residentPreset} from "../community152/presence";
import {MapResidents} from "../community154/MapResidents";
import {activityLabel154} from "../community154/presence";
import {useGameStore} from "../store/useGameStore";
import {Art157a} from "../art/Art157a";
import {TrailContour095} from "../ui/TrailIcon095";
import {inviteCoop156,isCoopOpen156,refreshCoop156,useCoop156} from "./session";

export function CoopInvite156({targetId,regionId,onInvited}:{targetId:string;regionId:string;onInvited?:()=>void}) {
 const token=useGameStore(s=>s.token);
 const enabled=useCoop156(s=>s.enabled && (!s.regions||s.regions.includes(regionId)));
 const busy=useCoop156(s=>s.busy);
 const occupied=useCoop156(s=>isCoopOpen156(s.session));
 const [error,report]=useState<string>();
 if(!token||!enabled||occupied)return null;
 return <div className="coop156-invite">
  <button type="button" className="iron-btn" data-coop156-invite={targetId} data-coop156-region={regionId}
   disabled={busy} onClick={async()=>{
    report(undefined);
    if(await inviteCoop156(token,targetId,regionId))onInvited?.();
    else report(useCoop156.getState().error??"Приглашение не удалось отправить.");
   }}><Art157a className="coop156-entry-icon" name="14_invite" fallback={<TrailContour095 name="note"/>}/> Позвать в вылазку</button>
  {error&&<p role="alert">{error}</p>}
 </div>;
}

export function CoopCompanions156({regionId,onInvited}:{regionId?:string;onInvited?:()=>void}) {
 const token=useGameStore(s=>s.token);
 const feature=useCoop156(s=>s.enabled);
 useEffect(()=>{if(token&&feature&&regionId)void refreshCoop156(token,false,true);},[token,feature,regionId]);
 const enabled=useCoop156(s=>s.enabled && !!regionId && (!s.regions||s.regions.includes(regionId)));
 const roster=useGameStore(s=>s.mapPresence);
 const [pick,setPick]=useState<string>();
 if(!regionId||!enabled)return null;
 const players=roster.filter(p=>p.location===regionId && !["combat","spirit","rest","wounded"].includes(p.activity??""));
 const player=players.find(p=>p.id===pick);
 return <div data-coop156-companions={regionId}>
  {players.length?<MapResidents players={players} onPick={setPick}/>:<p>На этой тропе пока никого нет.</p>}
  {player&&<ResidentProfile key={player.id} r={player} preset={residentPreset(player)} profession={player.profession?.name}
    statusLabel={activityLabel154(player.activity)??"На тропе"} close={()=>setPick(undefined)}
    extra={<CoopInvite156 targetId={player.id} regionId={regionId} onInvited={()=>{setPick(undefined);onInvited?.();}}/>}/>}
 </div>;
}
