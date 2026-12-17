// Temporary same-origin dev entry: keep the current principal, never put the
// bearer in a URL, and never write it to localStorage or to a production page.
export const mire063Preview=import.meta.env.DEV&&import.meta.env.VITE_SHRON_MIRE063==="1"&&
  ["localhost","127.0.0.1","[::1]"].includes(location.hostname);

const key="shron:mire063:local-handoff";
const ttl=30*60*1000;
type Handoff={token:string;viewerId:string;expires:number};

export function handoffMire(token:string,viewerId:string){
 if(!mire063Preview||!token||!viewerId)return false;
 try{
  sessionStorage.setItem(key,JSON.stringify({token,viewerId,expires:Date.now()+ttl} satisfies Handoff));
  return true;
 }catch{return false;}
}
export function localMireHandoff():Handoff|undefined{
 if(!mire063Preview)return;
 const raw=sessionStorage.getItem(key);
 if(raw==null)return;
 let v:Partial<Handoff>;
 try{v=JSON.parse(raw)}catch{v={}}
 if(!v.token||!v.viewerId||!v.expires||Date.now()>=v.expires)
  throw new Error("Сессия расследования истекла. Открой журнал снова из избы.");
 return v as Handoff;
}
