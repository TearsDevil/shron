// The room retains a bounded server history. Track a contiguous read cursor
// plus individually observed messages above gaps, rather than acknowledging
// unseen messages just because a later message is on the screen.
export type Letter={id:string;seq:number;at:number;sender:string;name:string;text:string;replyTo?:string};
export type LetterHistory={lines:Letter[];through?:number};
export type ReadState={through:number;later:number[]};
const valid=(n:unknown):n is number=>typeof n==="number"&&Number.isSafeInteger(n)&&n>=0;
const MAX_SPARSE=100; // twice the authoritative 50-message room history
function compact(through:number, values:number[]):ReadState{
  const rest=new Set(values.filter(n=>valid(n)&&n>through));
  while(rest.delete(through+1))through++;
  return {through,later:[...rest].sort((a,b)=>a-b).slice(-MAX_SPARSE)};
}
export function decodeRead(raw:string|null):ReadState{
  if(raw){
    try{
      const val=JSON.parse(raw);
      // Preserve the previous (numeric) cursor without inventing read marks.
      if(valid(val))return {through:val,later:[]};
      if(val&&valid(val.through)&&Array.isArray(val.later))return compact(val.through,val.later);
    }catch{/* malformed or disabled storage */}
  }
  return {through:0,later:[]};
}
export function mergeRead(a:ReadState,b:ReadState):ReadState{
  return compact(Math.max(a.through,b.through),[...a.later,...b.later]);
}
// Keep the old scalar key readable for a client rollback; only the additive
// sparse record uses JSON. A previous 220 preview may also have JSON in the
// legacy key, so decode both and merge monotonically.
export function decodeReadPair(legacy:string|null,sparse:string|null):ReadState{
  return mergeRead(decodeRead(legacy),decodeRead(sparse));
}
export function readWrites(state:ReadState,legacy:string,sparse:string):{legacy?:string;sparse?:string}{
  const next={legacy:String(state.through),sparse:JSON.stringify(state)};
  return {...(legacy!==next.legacy?{legacy:next.legacy}:{}),...(sparse!==next.sparse?{sparse:next.sparse}:{})};
}
export function countUnread(lines:Letter[],state:ReadState,me:string,ignored:string[]):Letter[]{
  return lines.filter(m=>m.sender!==me&&!ignored.includes(m.sender)&&m.seq>state.through&&!state.later.includes(m.seq));
}
export function markViewed(state:ReadState,lines:Letter[],observed:ReadonlySet<number>,me:string):ReadState{
  return compact(state.through,[...state.later,...lines.filter(m=>observed.has(m.seq)||m.sender===me).map(m=>m.seq)]);
}
export function sameRead(a:ReadState,b:ReadState){
  return a.through===b.through&&a.later.length===b.later.length&&a.later.every((n,i)=>n===b.later[i]);
}
// History and pushed LETTER events can overlap or arrive in either order.
// Bound only *after* deduplication, including while Telegram is suspended.
export function mergeLetters(previous:Letter[],incoming:Letter[]):Letter[]{
  const byId=new Map(previous.map(m=>[m.id,m]));
  // Persist the first immutable copy and avoid re-rendering for replay-only frames.
  for(const row of incoming)if(!byId.has(row.id))byId.set(row.id,row);
  const next=[...byId.values()].sort((a,b)=>a.seq-b.seq).slice(-50);
  return next.length===previous.length&&next.every((m,i)=>m===previous[i])?previous:next;
}


// Quotes are looked up from visible live history, never from a copied name or
// text in the reply itself. A hidden, expired or removed target has no preview.
export function visibleReply(lines:Letter[],id:string|undefined,ignored:string[]):Letter|undefined{
  return id?lines.find(m=>m.id===id&&!ignored.includes(m.sender)):undefined;
}
export function historyThrough(history:LetterHistory):number{
  return Math.max(0,history.through??0,...history.lines.map(m=>m.seq));
}
export function reconcileLetterHistory(previous:Letter[],history:LetterHistory):Letter[]{
  // A LETTER broadcast can arrive before the initial LETTERS snapshot. Keep
  // only events beyond its watermark; every older row is authoritative.
  return mergeLetters(history.lines,previous.filter(m=>m.seq>historyThrough(history)));
}
export function admitLetterDelta(previous:Letter[],incoming:Letter[],through:number):Letter[]{
  // A delayed HTTP receipt or WS frame may not resurrect a removed target.
  const present=new Set(previous.map(m=>m.id));
  return mergeLetters(previous,incoming.filter(m=>m.seq>through||present.has(m.id)));
}
