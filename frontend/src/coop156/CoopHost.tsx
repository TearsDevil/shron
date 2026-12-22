import {lazy,Suspense,useEffect} from "react";
import {useGameStore} from "../store/useGameStore";
import {Art157a} from "../art/Art157a";
import {TrailContour095} from "../ui/TrailIcon095";
import {isCoopOpen156,refreshCoop156,reopenCoop156,useCoop156} from "./session";
import "./coopEntry.css";

const Scene=lazy(()=>import("./CoopScene"));
export function CoopHost156() {
 const token=useGameStore(s=>s.token);
 const session=useCoop156(s=>s.session), visible=useCoop156(s=>s.visible);
 useEffect(()=>{if(token)void refreshCoop156(token);},[token]);
 if(!session||!token)return null;
 return visible
  ? <Suspense fallback={<button type="button" className="coop156-entrance" disabled><Art157a className="coop156-entry-icon" name="21_wait" fallback={<TrailContour095 name="eye"/>}/> Ищем тропу…</button>}><Scene token={token} session={session}/></Suspense>
  : isCoopOpen156(session)?<button type="button" className="coop156-entrance" data-coop156-open onClick={reopenCoop156}>
    <Art157a className="coop156-entry-icon" name={session.status==="invited"?"14_invite":"17_partner"} fallback={<TrailContour095 name="note"/>}/> {session.status==="invited"?(session.incoming?"Приглашение":"Совместная вылазка"):"Совместная вылазка"}
   </button>:null;
}
