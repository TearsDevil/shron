export type Known230={id:string;title:string}[];
export type Projection230={level:number;xp:number;earned:number;unspent:number;guideSeen:boolean};
export type Observed230={level:number;earned:number;known:string[]};
type Level230={kind:"level";level:number;gain:number};
type Tale230={kind:"tale";storyId:string};
export type ProgressNotice230=({kind:"guide"}|Level230|Tale230)&{title:string;text:string};

function levelNotice230(level:number,gain:number):ProgressNotice230{
 return {kind:"level",level,gain,title:`${level}-й уровень!`,text:gain?`Очки развития: +${gain}. Распредели их в профиле героя.`:"Опыт сделал тебя сильнее. Проверь профиль героя."};
}
function taleNotice230(tale:Known230[number]):ProgressNotice230{
 return {kind:"tale",storyId:tale.id,title:"Новое предание",text:`«${tale.title}». У очага открой «Предания», чтобы увидеть запись и вернуться к истории.`};
}

/** Observe actual accepted snapshots, not speculative XP or author-side tales.
 * A first snapshot establishes a baseline; later snapshots are monotonic for
 * announcements only, never for the actual displayed free-point balance.
 */
export function observe230(prior:Observed230|undefined,p:Projection230,known:Known230){
 const level=prior?Math.max(prior.level,p.level):p.level;
 const earned=prior?Math.max(prior.earned,p.earned):p.earned;
 const notices:ProgressNotice230[]=[];
 if(prior&&p.level>prior.level)notices.push(levelNotice230(p.level,Math.max(0,p.earned-prior.earned)));
 if(prior)for(const tale of known)if(!prior.known.includes(tale.id))notices.push(taleNotice230(tale));
 const ids=[...new Set([...(prior?.known??[]),...known.map(t=>t.id)])];
 return {next:prior&&level===prior.level&&earned===prior.earned&&ids.length===prior.known.length?prior:{level,earned,known:ids},notices};
}

// Never persist arbitrary display prose or hidden tale names. Pending visual
// receipts survive a reload until actually displayed; live server values
// still determine eligibility. The guide marker is persisted server-side.
export function serializeNotices230(observed:Observed230,queue:readonly ProgressNotice230[]){
 return {...observed,pending:queue.filter(n=>n.kind!=="guide").slice(-6).map(n=>n.kind==="level"?
  {kind:"level",level:n.level,gain:n.gain}:{kind:"tale",storyId:n.storyId})};
}
const integer230=(v:unknown):v is number=>typeof v==="number"&&Number.isSafeInteger(v)&&v>=0;
export function restoreObserved230(value:unknown):Observed230|undefined{
 if(typeof value!=="object"||!value)return;
 const raw=value as Partial<Observed230>;
 if(!integer230(raw.level)||raw.level<1||raw.level>50||!integer230(raw.earned)||!Array.isArray(raw.known)||raw.known.length>4||
    !raw.known.every(x=>typeof x==="string"&&x.length<=64))return;
 return {level:raw.level,earned:raw.earned,known:[...raw.known]};
}
export function restoreNotices230(value:unknown,p:Projection230,known:Known230):ProgressNotice230[]{
 if(!restoreObserved230(value))return [];
 const rows=(value as {pending?:unknown}).pending;
 if(!Array.isArray(rows))return [];
 const notices:ProgressNotice230[]=[],seen=new Set<string>();
 for(const row of rows.slice(-6)){
  if(!row||typeof row!=="object")continue;
  let notice:ProgressNotice230|undefined,fingerprint="";
  if(row.kind==="level"&&integer230(row.level)&&row.level>1&&row.level<=p.level&&integer230(row.gain)&&row.gain<=p.earned){
   fingerprint="level:"+row.level;notice=levelNotice230(row.level,row.gain);
  }
  if(row.kind==="tale"){
   const tale=known.find(t=>t.id===row.storyId);
   if(tale){fingerprint="tale:"+tale.id;notice=taleNotice230(tale);}
  }
  if(notice&&!seen.has(fingerprint)){seen.add(fingerprint);notices.push(notice);}
 }
 return notices;
}

// In-memory confirmation from an already successful authenticated ACK bridges
// the brief gap before the next full authoritative snapshot arrives.
const acknowledged230=new Set<string>();
export function guideKnown230(id:string|undefined){return !!id&&acknowledged230.has(id)}
export function rememberGuide230(id:string|undefined){if(id)acknowledged230.add(id)}
