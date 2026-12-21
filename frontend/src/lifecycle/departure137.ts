// The only second request on a slow departure is an authoritative read. A
// read that still sees the cabin cannot release the mutation lock or start a retry.
export const isDeparture137=(action:string)=>action==="depart"||action.startsWith("depart:");
export function confirmsDeparture137<T extends {revision:number;edge?:unknown}>(state:T,before:number){
  return state.revision>before&&Boolean(state.edge);
}

export async function confirmedDeparture137<T extends {revision:number;edge?:unknown}>(
  post:Promise<T>,snapshot:(signal:AbortSignal)=>Promise<T>,before:number,isVisible:()=>boolean,delay=750,
):Promise<T>{
  const read=new AbortController();
  let timer:ReturnType<typeof setTimeout>;
  const recovery=new Promise<T>(resolve=>{
    timer=setTimeout(()=>{
      if(!isVisible())return;
      void snapshot(read.signal).then(result=>{
        if(!read.signal.aborted&&confirmsDeparture137(result,before))resolve(result);
      }).catch(()=>{/* The original command remains in flight. */});
    },delay);
  });
  try{return await Promise.race([post,recovery]);}
  finally{clearTimeout(timer!);read.abort();}
}

// Keep one observation per boundary without growing the User Timing buffer.
export function markTravel137(phase:string){
  const name="shron-travel:"+phase;
  performance.clearMarks(name);
  performance.mark(name);
}
