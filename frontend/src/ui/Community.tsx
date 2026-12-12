import {useState} from "react";
import {useGameStore} from "../store/useGameStore";
import {request,gameApi} from "../api/client";
import type {HutSnapshot} from "../types/game";

const names:Record<string,string>={dry_branch:"Сухой сук",bast:"Лыко",wolf_fang:"Волчий клык",marsh_ore:"Болотная руда",rusty_nails:"Гвозди",bog_amber:"Янтарь",marsh_slime:"Болотная слизь",eternal_ember:"Вечный уголь",rune_key:"Рунный ключ"};
export function Community(){
 const {hut,me,residents,rooms}=useGameStore(s=>s.snapshot!);
 const [busy,wait]=useState(false);
 const [note,show]=useState("");
 const floor=hut.next_floor;
 async function act(code:string){
   const token=useGameStore.getState().token!;
   wait(true);
   try{
    const res=await request<{snapshot:HutSnapshot;result:{note:string}}>("/hut/community",token,{code,revision:hut.world_flags.community_rev||0});
    useGameStore.setState({snapshot:res.snapshot});show(res.result.note)
   }catch(e){show((e as Error).message);useGameStore.setState({snapshot:await gameApi.getSnapshot(token)})}
   finally{wait(false)}
 }
 const btn=(code:string,title:string)=><button key={code} className="birch-choice" disabled={busy} onClick={()=>act(code)}>{title}</button>
 return <div>
 <p>{residents.map(r=>(r.is_online?"● ":"○ ")+r.name).join(" · ")}</p>
 <strong>{note||hut.world_flags.community_note}</strong>
 {btn("reinforce","Укрепить дверь · 1 сухой сук")}
 <p>Открыто · {rooms.filter(r=>r.is_unlocked).map(r=>r.name).join(", ")}</p>
 {floor && <><p>{floor.name}</p>
 {Object.entries(floor.cost).map(([k,v])=><div key={k}>{names[k]||k} · {hut.shared_storage[k]||0}/{v}</div>)}
 {btn("unlock","Открыть этаж из общих запасов")}</>}
 <details><summary>Внести одну единицу в ларь</summary>
 {me.inventory.filter(i=>i.category==="RESOURCE").map(i=>btn(i.template_code,(names[i.template_code]||i.name)+" × "+i.quantity))}</details></div>
}
