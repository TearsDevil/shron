import {createRoot} from "react-dom/client";
import MireStory064,{type StoryTransport} from "./MireStory064";
import {ApiFailure,enabled,session,readMire,sendMire} from "./api";

let token="";
const transport:StoryTransport={
 async read(signal){
  if(!token)token=await session(signal);
  try{return await readMire(token,signal)}
  catch(e){
   if(!(e instanceof ApiFailure)||e.status!==401)throw e;
   token=await session(signal);return readMire(token,signal);
  }
 },
 send:(revision,action,options,signal)=>sendMire(token,signal,revision,action,options),
};
document.body.classList.add("combat-demo");
createRoot(document.getElementById("mire063")!).render(enabled?<MireStory064 transport={transport}/>:
 <main className="combat-off">Расследование выключено. Нужны локальный клиент и отдельная тестовая база.</main>);
