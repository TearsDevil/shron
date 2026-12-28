import {admitsClock223,advanceClock223,beginRequest223,currentRequest223,newestSparks223,projectionClock223,requestStamp223,resetGeneration223,stampResponse223,validVitals223,type ProjectionClock223,type SelfVitals223} from "./snapshot223";
import type {SparksState153} from "../sparks153/model";
import {mergeLetters,admitLetterDelta,reconcileLetterHistory,historyThrough,type LetterHistory,type Letter} from "../community220/readCursor";
export type {Letter} from "../community220/readCursor";
import {clearCoop157,refreshCoop157} from "../coop157/session";
import {clearCoop156,markCoopOffline156,refreshCoop156} from "../coop156/session";
import {mapRoster154} from "../community154/mapWire";
import type {MapPresencePlayer154} from "../community154/presence";
import {isForeground136,subscribeForeground136} from "../lifecycle/foreground136";
import { create } from "zustand";
import {applyWalk,elapsedWalk,finishWalk,mergeResident,replaceResident,type WalkEvent} from "../community152/presence";
import { gameApi, ApiResponseError, type CraftResult } from "../api/client";
import { openTelegramFullscreen } from "../telegram";
import type {
  CraftingBook,
  HutSnapshot,
  ModalKind,
  ResidentPublic,
  TraitCode,
} from "../types/game";
interface ChroniclePopupData {
  title: string;
  body: string;
  lootSummary?: string[];
}
interface GameStore {
  token: string | null;
  snapshot: HutSnapshot | null;
  liveResidents: ResidentPublic[] | null;
  mapPresence: MapPresencePlayer154[];
  craftingBook: CraftingBook | null;
  craftingBookStatus: "idle" | "loading" | "ready" | "error";
  isLoading: boolean;
  restoring: boolean;
  reconnecting: boolean;
  error: string | null;
  activeModal: ModalKind;
  toast: string | null;
  chroniclePopup: ChroniclePopupData | null;
  wsConnected: boolean;
  publishSnapshot223:(incoming:HutSnapshot)=>boolean;
  publishVitals223:(incoming:{serverTime?:number;revision:number;selfVitals?:SelfVitals223;sparks153?:SparksState153;edge?:unknown})=>boolean;
  refreshSnapshot223:()=>Promise<boolean>;
  initGame: () => Promise<void>;
  disposeGame: () => void;
  setActiveModal: (modal: ModalKind) => void;
  closeChroniclePopup: () => void;
  showToast: (text: string) => void;
  clearToast: () => void;
  moveLocalCharacter: (roomLocation: string, posX: number, posY: number) => void;
  stokeStove: (choice: TraitCode) => Promise<void>;
  startScout: () => Promise<void>;
  claimScout: () => Promise<void>;
  unlockHatch: () => Promise<void>;
  firstCraft: () => Promise<void>;
  contributeCommunity: (target: "DOOR" | "BUTCHERY") => Promise<void>;
  loadCraftingBook: (force?: boolean) => Promise<void>;
  craftItem: (payload: {
    base_item_id: string;
    binding_item_id: string | null;
    working_part_item_id: string | null;
    catalyst_item_id: string | null;
  }) => Promise<CraftResult | null>;
  salvageItem: (itemId: string, component?:boolean, confirmValuable?:boolean) => Promise<void>;
  transcribeRiddle: (recipeCode: string) => Promise<void>;
  toggleEquip: (itemId: string, equip: boolean) => Promise<void>;
}
let wsInstance: WebSocket | null = null;
let pending: AbortController | undefined;
let reconnectTimer: number | null = null;
let toastTimer: number | null = null;
let releaseSocket: (()=>void) | undefined;
let releaseNetwork: (()=>void) | undefined;
let lifecycle = 0;
export const useLetters=create<{lines:Letter[];through:number}>(()=>({lines:[],through:0}));
export function receive(lines:Letter[]){
  const {lines:previous,through}=useLetters.getState();
  const next=admitLetterDelta(previous,lines,through);
  if(next!==previous)useLetters.setState({lines:next});
}
function receiveHistory(history:LetterHistory){
  const {lines,through}=useLetters.getState();
  const watermark=historyThrough(history);
  if(history.through!==undefined&&watermark<through)return;
  useLetters.setState({lines:reconcileLetterHistory(lines,history),through:Math.max(through,watermark)});
}
function buildWsUrl(hutId: string): string {
  const apiEnv = import.meta.env.VITE_API_URL as string | undefined;
  if (apiEnv && apiEnv.startsWith("http")) {
    const wsBase = apiEnv.replace(/^http/, "ws").replace(/(?:\/api)?\/$|\/api$/, "");
    return `${wsBase}/ws/hut/${hutId}`;
  }
  const proto = window.location.protocol === "https:" ? "wss:" : "ws:";
  return `${proto}//${window.location.host}/ws/hut/${hutId}`;
}
export const useGameStore = create<GameStore>((set, get) => {
  let snapshotClock:ProjectionClock223|undefined;
  let lastFullAt=-Infinity;
  let refreshFlight:{token:string;controller:AbortController;promise:Promise<boolean>}|undefined;
  let reconcileTimer:number|undefined;
  const stopRefresh=()=>{
    refreshFlight?.controller.abort();refreshFlight=undefined;
    if(reconcileTimer!==undefined){window.clearTimeout(reconcileTimer);reconcileTimer=undefined;}
  };
  const reconcile=()=>{
    if(!isForeground136()||!navigator.onLine||reconcileTimer!==undefined)return;
    reconcileTimer=window.setTimeout(()=>{
      reconcileTimer=undefined;void get().refreshSnapshot223();
    },150);
  };
  const publishSnapshot=(incoming:HutSnapshot)=>{
    const current=get().snapshot,token=get().token,stamp=requestStamp223(incoming);
    if(!current||current.me.id!==incoming.me.id||!currentRequest223(stamp,token))return false;
    const clock=projectionClock223({serverTime:incoming.serverTime,revision:incoming.me.motion_rev},stamp);
    if(!admitsClock223(snapshotClock,clock)){
      // A confirmed mutation may have completed out of request order. Never
      // replay it; one fresh read reconciles resource/item/condition facts.
      if(stamp?.mutation)reconcile();
      return false;
    }
    snapshotClock=advanceClock223(snapshotClock,clock);lastFullAt=performance.now();
    const sparks153=newestSparks223(current.me.sparks153,incoming.me.sparks153);
    set({snapshot:sparks153===incoming.me.sparks153?incoming:{...incoming,me:{...incoming.me,sparks153}}});
    return true;
  };
  let bookLoad: {token:string;controller:AbortController;promise:Promise<void>} | undefined;
  let loadedBook: {token:string;key:string;at:number} | undefined;
  const bookKey=(s:HutSnapshot)=>JSON.stringify([s.hut.id,s.me.onboarding_step,
    s.rooms.find(r=>r.room_code==="cellar_1")?.stations?.workbench,
    Object.entries(s.hut.shared_storage??{}).sort(([a],[b])=>a.localeCompare(b)),
    s.me.inventory.map(i=>JSON.stringify([i.id,i.quantity,i.durability,i.equipped_slot])).sort()]);
  const stopSocket=()=>{
    releaseSocket?.();releaseSocket=undefined;
    if(wsInstance){wsInstance.onclose=null;wsInstance.close();wsInstance=null;}
    if(reconnectTimer!==null){window.clearTimeout(reconnectTimer);reconnectTimer=null;}
    if(get().mapPresence.length)set({mapPresence:[]});
  };
  const connectWs = (hutId: string, token: string) => {
    if(!isForeground136()||!navigator.onLine)return;
    stopSocket();
    const ws = new WebSocket(buildWsUrl(hutId), ["shron", token]);
    wsInstance = ws;
    let heartbeat:number|undefined, pongDeadline:number|undefined;
    let read:AbortController|undefined;
    let queuedLetters:Letter[]=[];
    let queuedHistory:LetterHistory|undefined;
    const effects=new Map<string,number>();
    const walked=new Map<string,number>();
    const beforeInitial=new Set<string>();
    const rows=()=>get().liveResidents??get().snapshot?.residents??[];
    let initial=false;
    const openingRequest=beginRequest223(token);
    const clearEffects=()=>{
      for(const id of effects.values())window.clearTimeout(id);
      effects.clear();
    };
    const stopPong=()=>{window.clearTimeout(pongDeadline);pongDeadline=undefined;};
    const clearJobs=()=>{
      read?.abort();read=undefined;window.clearInterval(heartbeat);heartbeat=undefined;stopPong();clearEffects();
    };
    const later=(key:string,action:()=>void,ms:number)=>{
      window.clearTimeout(effects.get(key));
      effects.set(key,window.setTimeout(()=>{effects.delete(key);action();},ms));
    };
    const ping=(map=false)=>{
      if(wsInstance!==ws||ws.readyState!==WebSocket.OPEN)return;
      const hidden=!isForeground136();
      ws.send(JSON.stringify({type:"PING",hidden,...(map&&!hidden?{map:true}:{})}));
      if(!hidden&&pongDeadline===undefined)
        pongDeadline=window.setTimeout(()=>{if(wsInstance===ws)ws.close();},8000);
    };
    const heartbeatStart=(map=false)=>{
      window.clearInterval(heartbeat);
      ping(map);
      if(isForeground136())heartbeat=window.setInterval(()=>ping(),15000);
    };
    ws.onopen = () => {
      if (wsInstance !== ws) return;
      set({ wsConnected: true, reconnecting:false });
      heartbeatStart();
      window.dispatchEvent(new Event("shron:chronicle158:update"));
      void refreshCoop156(token); void refreshCoop157(token);
    };
    const patch=(id:string,fn:(r:ResidentPublic)=>ResidentPublic)=>{
      if(wsInstance!==ws)return;
      const previous=rows(), row=previous.find(r=>r.id===id);
      if(!row)return;
      const next=replaceResident(previous,fn(row));
      if(next!==previous){if(!initial)beforeInitial.add(id);set({liveResidents:next});}
    };
    const upsert=(row:ResidentPublic)=>{
      if(!initial)beforeInitial.add(row.id);
      const previous=rows();
      set({liveResidents:replaceResident(previous,mergeResident(row,previous.find(r=>r.id===row.id)))});
    };
    const syncRows=(fresh:ResidentPublic[],keep:(id:string)=>boolean)=>{
      const previous=new Map(rows().map(r=>[r.id,r]));
      const next=fresh.map(r=>keep(r.id)?previous.get(r.id)??r:mergeResident(r,previous.get(r.id)));
      const seen=new Set(next.map(r=>r.id));
      for(const [id,r] of previous)if(!seen.has(id)&&keep(id))next.push(r);
      return next;
    };
    let again=false,missed=false;
    const refresh=async()=>{
      if(!isForeground136()||wsInstance!==ws)return;
      if(read){again=true;return;}
      const controller=read=new AbortController();
      const timeout=window.setTimeout(()=>controller.abort(),6000);
      try{
        // Peer messages are authoritative for changes received during an HTTP read.
        // A simultaneous local action must not drop the updates to the other players.
        for(let attempt=0;attempt<2;attempt++){
          again=false;
          const baseline=new Map(rows().map(r=>[r.id,r]));
          const fresh=await gameApi.getSnapshot(token,controller.signal);
          if(wsInstance!==ws||!isForeground136()||controller.signal.aborted)return;
          const changed=new Set(rows().filter(r=>baseline.get(r.id)!==r).map(r=>r.id));
          const liveResidents=syncRows(fresh.residents,id=>changed.has(id));
          publishSnapshot(fresh);set({liveResidents});
          if(!again)break;
        }
      }catch{/* Do not close a healthy socket just because an HTTP snapshot failed. */}
      finally{window.clearTimeout(timeout);if(read===controller)read=undefined;}
    };
    const finish=(id:string,rev:number,delay:number)=>{
      if(delay<=0)patch(id,r=>finishWalk(r,rev));
      else later(id+":walk",()=>patch(id,r=>finishWalk(r,rev)),delay);
    };
    const activity=()=>{
      if(!isForeground136()){
        missed ||= Boolean(read||effects.size);
        ping();clearJobs();
        if(get().mapPresence.length)set({mapPresence:[]});
      }else if(ws.readyState===WebSocket.OPEN){
        heartbeatStart(true);
        void refreshCoop156(token,false,true); void refreshCoop157(token,false,true);
        for(const row of rows()){
          if(row.walk)finish(row.id,row.walk.rev,row.walk.ms-elapsedWalk(row.walk,performance.now()));
          if(row.activity)patch(row.id,r=>r.activity?{...r,activity:undefined}:r);
        }
        if(queuedHistory){receiveHistory(queuedHistory);queuedHistory=undefined;}
        if(queuedLetters.length){receive(queuedLetters);queuedLetters=[];}
        if(missed){missed=false;void refresh();}
      }
    };
    const unsubscribe=subscribeForeground136(activity);
    releaseSocket=()=>{unsubscribe();clearJobs();};
    ws.onmessage = (ev) => {
      try {
        if(wsInstance!==ws)return;
        const msg = JSON.parse(String(ev.data)) as { type: string; payload: unknown };
        if(msg.type==="PONG"){stopPong();return;}
        if(msg.type==="BED_SLEEP251"){if(isForeground136()){window.dispatchEvent(new Event("shron:bed-sleep251"));void refresh();}else missed=true;return;}
        if(msg.type==="needs170:update"){if(isForeground136()){window.dispatchEvent(new Event("shron:needs170:update"));void refresh();}else missed=true;return;}
        if(msg.type==="chronicle158:update"){if(isForeground136())window.dispatchEvent(new Event("shron:chronicle158:update"));return;}
        if(msg.type==="coop157:update"){if(isForeground136())void refreshCoop157(token,false,true);return;}
        if(msg.type==="coop156:update"){if(isForeground136())void refreshCoop156(token,false,true);return;}
        if(msg.type==="MAP_PRESENCE"){
          if(isForeground136())set({mapPresence:mapRoster154(msg.payload,get().snapshot?.me.id)});
          return;
        }
        if(!isForeground136()){
          // Preserve letters during a short minimize, but do not render or animate.
          if(msg.type==="LETTERS")queuedHistory=msg.payload as LetterHistory;
          else if(msg.type==="LETTER")queuedLetters=mergeLetters(queuedLetters,[msg.payload as Letter]);
          else missed=true;
          return;
        }
        if (msg.type === "HUT_SNAPSHOT") {
          const snapshot=msg.payload as HutSnapshot;
          const liveResidents=syncRows(snapshot.residents,id=>beforeInitial.has(id));
          stampResponse223(snapshot,openingRequest);publishSnapshot(snapshot);set({liveResidents});
          initial=true;beforeInitial.clear();
        } else if(msg.type==="LETTERS")receiveHistory(msg.payload as LetterHistory);
        else if(msg.type==="LETTER")receive([msg.payload as Letter]);
        else if(msg.type==="PLAYER_JOINED"||msg.type==="PLAYER_UPDATED")upsert(msg.payload as ResidentPublic);
        else if(msg.type==="PLAYER_OFFLINE"){
          const {char_id:id}=msg.payload as {char_id:string};
          markCoopOffline156(id);
          for(const kind of ["walk","activity"]){
            const key=id+":"+kind;
            window.clearTimeout(effects.get(key));effects.delete(key);
          }
          patch(id,r=>({...r,is_online:false,walk:undefined,activity:undefined}));
          const roster=get().mapPresence;
          if(roster.some(r=>r.id===id))set({mapPresence:roster.filter(r=>r.id!==id)});
        }
        else if(msg.type==="PRESENCE"){
          const m=msg.payload as {id:string;away:boolean};
          patch(m.id,r=>r.away===m.away?r:{...r,away:m.away});
          const roster=get().mapPresence;
          if(m.away&&roster.some(r=>r.id===m.id))set({mapPresence:roster.filter(r=>r.id!==m.id)});
        }
        else if(msg.type==="WALK"){
          const m=msg.payload as WalkEvent;
          if((walked.get(m.id)??-1)>=m.rev)return;
          const row=rows().find(r=>r.id===m.id&&r.is_online&&r.in_home);
          if(!row){void refresh();return;}
          const moving=applyWalk(row,m,performance.now());
          if(moving===row)return;
          walked.set(m.id,m.rev);
          patch(m.id,()=>moving);
          finish(m.id,m.rev,m.ms);
        }else if(msg.type==="ACTIVITY"){
          const m=msg.payload as {id:string;action:string};
          if(m.action==="floor172:unlock")window.dispatchEvent(new Event("shron:floor172:unlock"));
          if(m.action==="floor174:unlock"||m.action==="floor174:restore")window.dispatchEvent(new Event("shron:floor174:changed"));
          if(["floor176:unlock","floor176:credit","floor176:restore"].includes(m.action))window.dispatchEvent(new Event("shron:floor176:changed"));
          if((m.action==="floor194:open"||m.action.startsWith("floor194:open:")))window.dispatchEvent(new Event("shron:floor194:changed"));
          const activity=((m.action==="floor194:open"||m.action.startsWith("floor194:open:"))?"Открытие капища":undefined)||({"floor172:unlock":"Открытие погреба","floor174:unlock":"Открытие плавильни","floor174:restore":"Восстановление горна","floor176:unlock":"Открытие чулана","floor176:credit":"Подготовка горна","floor176:restore":"Розжиг котла","floor176:treat":"Обработка травмы",craft:"Ремесло",repair:"Ремонт снаряжения",heal:"Лечение",eat:"Еда",ignite:"Растопка печи",fuel:"Добавление топлива",mend_stove:"Ремонт печи",rest_bench:"Отдых",reinforce:"Укрепление двери",build_bench:"Строительство лавки",unlock:"Открытие этажа"} as Record<string,string>)[m.action]||"Пополнение ларя";
          patch(m.id,r=>({...r,activity}));
          later(m.id+":activity",()=>patch(m.id,r=>r.activity===activity?{...r,activity:undefined}:r),4000);
        }else void refresh();
      } catch {
        // Игнорируем некорректные фреймы.
      }
    };
    ws.onclose = () => {
      if (wsInstance === ws) {
        wsInstance = null;
        releaseSocket?.();releaseSocket=undefined;
        set({liveResidents:rows().map(r=>({...r,is_online:false,walk:undefined,activity:undefined})),
          mapPresence:[],wsConnected:false,reconnecting:true});
        if(isForeground136()&&navigator.onLine)reconnectTimer = window.setTimeout(() => {reconnectTimer=null;connectWs(hutId,token);}, 2500);
      }
    };
  };
  return {
    token: null,
    snapshot: null,
    liveResidents: null,
    mapPresence: [],
    craftingBook: null,
    craftingBookStatus: "idle",
    restoring:false,
    reconnecting:false,
    isLoading: true,
    error: null,
    activeModal: "NONE",
    toast: null,
    chroniclePopup: null,
    wsConnected: false,
    publishSnapshot223:publishSnapshot,
    publishVitals223:(incoming)=>{
      const current=get().snapshot,token=get().token,stamp=requestStamp223(incoming);
      if(!current||!currentRequest223(stamp,token)||!validVitals223(incoming.selfVitals))return false;
      const clock=projectionClock223(incoming,stamp);
      if(!admitsClock223(snapshotClock,clock))return false;
      snapshotClock=advanceClock223(snapshotClock,clock);
      const sparks153=newestSparks223(current.me.sparks153,incoming.sparks153);
      const {hp,max_hp,stamina,max_stamina,has_chill,status}=incoming.selfVitals;
      // Away scenes display their own authoritative encounter counters. The
      // shared store keeps persistent fields, but the new command clock
      // fences an older cabin snapshot that arrives after departure.
      set({snapshot:{...current,serverTime:incoming.serverTime??current.serverTime,me:{...current.me,hp,max_hp,stamina,max_stamina,
        ...(typeof has_chill==="boolean"?{has_chill}:{}),...(status?{status}:{}),
        ...(incoming.edge?{in_home:false,on_road:true}:{}),sparks153,motion_rev:incoming.revision}}});
      return true;
    },
    refreshSnapshot223:()=>{
      const token=get().token;
      if(!token||!isForeground136()||!navigator.onLine)return Promise.resolve(false);
      if(refreshFlight?.token===token)return refreshFlight.promise;
      const controller=new AbortController();
      const timeout=window.setTimeout(()=>controller.abort(),6000);
      const promise=gameApi.getSnapshot(token,controller.signal).then(snapshot=>
        !controller.signal.aborted&&get().token===token&&publishSnapshot(snapshot)
      ).catch(()=>false).finally(()=>{
        window.clearTimeout(timeout);
        if(refreshFlight?.controller===controller)refreshFlight=undefined;
      });
      refreshFlight={token,controller,promise};
      return promise;
    },
    initGame: async () => {
      useLetters.setState({lines:[],through:0});
      clearCoop156(); clearCoop157();
      get().clearToast();
      const current = ++lifecycle;
      resetGeneration223();snapshotClock=undefined;lastFullAt=-Infinity;stopRefresh();
      releaseNetwork?.(); releaseNetwork=undefined; stopSocket();
      pending?.abort();
      const attempt = pending = new AbortController();
      const timeout = window.setTimeout(() => attempt.abort(), 35000);
      bookLoad?.controller.abort(); bookLoad=undefined; loadedBook=undefined;
      set({ token:null, snapshot:null, activeModal:"NONE", chroniclePopup:null, isLoading: true, restoring:false, error: null, craftingBook:null, craftingBookStatus:"idle", liveResidents:null, mapPresence:[], wsConnected:false, reconnecting:false });
      try {
        openTelegramFullscreen();
        const auth = await gameApi.authTelegram(attempt.signal, () => {
          if (current === lifecycle) set({restoring:true});
        });
        if (current !== lifecycle) return;
        snapshotClock=projectionClock223({serverTime:auth.snapshot.serverTime,revision:auth.snapshot.me.motion_rev},requestStamp223(auth.snapshot));lastFullAt=performance.now();
        set({
          token: auth.access_token,
          snapshot: auth.snapshot,
          liveResidents: auth.snapshot.residents.map(r=>({...r,is_online:false})),
          isLoading: false,
        });
        const wake=()=>{
          if(current===lifecycle && isForeground136() && navigator.onLine && !wsInstance && reconnectTimer===null)
            connectWs(auth.snapshot.hut.id,auth.access_token);
        };
        // Status notifications belong to the visible action. Telegram can
        // suspend a webview without running the remaining wall-clock timer.
        const visibility=()=>{if(!isForeground136()){get().clearToast();stopRefresh();}else wake();};
        const unsubscribe=subscribeForeground136(visibility);
        window.addEventListener("online",wake);
        releaseNetwork=()=>{unsubscribe();window.removeEventListener("online",wake);};
        wake();
      } catch (err) {
        if (current !== lifecycle) return;
        set({
          isLoading: false,
          error: attempt.signal.aborted ? "Сервер долго не отвечает" : err instanceof ApiResponseError && [401,426,503].includes(err.status) ? err.message : "Проверьте связь и откройте игру из @ShronGameBot",
        });
      } finally {
        window.clearTimeout(timeout);
        if (pending===attempt) pending=undefined;
      }
    },
    disposeGame: () => {
      clearCoop156(); clearCoop157();
      lifecycle++;resetGeneration223();snapshotClock=undefined;lastFullAt=-Infinity;stopRefresh();
      bookLoad?.controller.abort(); bookLoad=undefined; loadedBook=undefined;
      pending?.abort();
      releaseNetwork?.();releaseNetwork=undefined;
      stopSocket();
      get().clearToast();
    },
    setActiveModal: (modal) => {
      if(get().activeModal===modal)return;
      if(get().snapshot?.me.sleeping251&&!get().snapshot?.me.sparks153?.spirit&&!["NONE","BAG","CHARACTER201","CHRONICLE","COMMUNITY_CHRONICLE"].includes(modal)){
        get().showToast("Герой спит. Доступны снаряжение и летопись.");return;
      }
      get().clearToast();
      set({ activeModal: modal });
      // Local-only panels don't run a narrative command. Reconcile once if
      // the last full projection has aged; coalesce repeated opens and reads.
      if(modal!=="NONE"&&get().snapshot?.me.in_home&&performance.now()-lastFullAt>=4000)
        void get().refreshSnapshot223();
      if (modal === "WORKBENCH") {
        void get().loadCraftingBook();
      }
    },
    closeChroniclePopup: () => {get().clearToast();set({ chroniclePopup: null });},
    clearToast: () => {
      if(toastTimer!==null){window.clearTimeout(toastTimer);toastTimer=null;}
      if(get().toast!==null)set({toast:null});
    },
    showToast: (text) => {
      if(toastTimer!==null){window.clearTimeout(toastTimer);toastTimer=null;}
      if(!isForeground136()){get().clearToast();return;}
      set({toast:text});
      toastTimer=window.setTimeout(()=>{toastTimer=null;set({toast:null});},3400);
    },
    moveLocalCharacter: (roomLocation, posX, posY) => {
      const { token, snapshot } = get();
      if (!token || !snapshot) return;
      void gameApi.moveCharacter(token, roomLocation, posX, posY).then((position) => {
        const current = get().snapshot;
        if (get().token!==token||!current || current.me.id !== snapshot.me.id || (current.me.motion_rev??0)>(snapshot.me.motion_rev??0)) return;
        set({ snapshot: {
          ...current,
          me: { ...current.me, ...position },
          residents: current.residents.map((resident) =>
            resident.id === current.me.id ? { ...resident, ...position } : resident
          ),
        } });
      }).catch((err: Error) => get().showToast(err.message));
    },
    stokeStove: async (choice) => {
      const token = get().token;
      if (!token) return;
      try {
        const res = await gameApi.stokeStove(token, choice);
        if(get().token!==token)return;
        publishSnapshot(res.snapshot);set({activeModal:"NONE"});
        get().showToast("Печь загудела теплом! Озноб отступил, дверь открыта.");
      } catch (err) {
        get().showToast(err instanceof Error ? err.message : "Не удалось растопить печь");
      }
    },
    startScout: async () => {
      const token = get().token;
      if (!token) return;
      try {
        const res = await gameApi.startScout(token);
        if(get().token!==token)return;
        publishSnapshot(res.snapshot);set({activeModal:"NONE"});
        get().showToast("Выживший вышел на Заросшую Опушку (30 сек)...");
      } catch (err) {
        get().showToast(err instanceof Error ? err.message : "Не удалось выйти в разведку");
      }
    },
    claimScout: async () => {
      const token = get().token;
      if (!token) return;
      try {
        const res = await gameApi.claimScout(token);
        if(get().token!==token)return;
        publishSnapshot(res.snapshot);set({
          activeModal: "NONE",
          chroniclePopup: {
            title: "Заросшая Опушка — Вылазка завершена",
            body: res.result.incident_text,
            lootSummary: res.result.loot.map((l) => `${l.name} ×${l.quantity}`),
          },
        });
      } catch (err) {
        get().showToast(err instanceof Error ? err.message : "Разведка ещё идёт");
      }
    },
    unlockHatch: async () => {
      const token = get().token;
      if (!token) return;
      try {
        const res = await gameApi.unlockHatch(token);
        if(get().token!==token)return;
        publishSnapshot(res.snapshot);set({
          chroniclePopup: {
            title: "Сырая клеть открыта",
            body: res.result.unlock_text,
          },
        });
      } catch (err) {
        get().showToast(err instanceof Error ? err.message : "Не удалось отпереть люк");
      }
    },
    firstCraft: async () => {
      const token = get().token;
      if (!token) return;
      try {
        const res = await gameApi.firstCraft(token);
        if(get().token!==token)return;
        publishSnapshot(res.snapshot);set({activeModal:"NONE"});
        get().showToast(`Смастерено: ${String(res.result.item_name ?? "Суковатая дубина")}`);
      } catch (err) {
        get().showToast(err instanceof Error ? err.message : "Ошибка сборки");
      }
    },
    contributeCommunity: async (target) => {
      const token = get().token;
      if (!token) return;
      try {
        const res = await gameApi.contributeCommunity(token, target);
        if(get().token!==token)return;
        publishSnapshot(res.snapshot);set({
          activeModal: "NONE",
          chroniclePopup: {
            title: "Первый вклад в общину",
            body: res.result.completion_text,
          },
        });
      } catch (err) {
        get().showToast(err instanceof Error ? err.message : "Не удалось сделать вклад");
      }
    },
    loadCraftingBook: async (force = false) => {
      const {token,snapshot}=get();
      if(!token||!snapshot)return;
      if(!force && bookLoad?.token===token)return bookLoad.promise;
      const key=bookKey(snapshot);
      // Only reuse a brief prefetch from this session and the same authoritative inventory.
      if(!force && loadedBook?.token===token && loadedBook.key===key &&
        Date.now()-loadedBook.at<15_000 && get().craftingBookStatus==="ready")return;
      bookLoad?.controller.abort();
      const controller=new AbortController();
      const timeout=window.setTimeout(()=>controller.abort(),10_000);
      set({craftingBookStatus:"loading"});
      let inventoryChanged=false;
      const promise=gameApi.getCraftingBook(token,controller.signal).then(book=>{
        if(bookLoad?.controller!==controller||get().token!==token)return;
        const current=get().snapshot;
        if(!current||bookKey(current)!==key){inventoryChanged=true;return;}
        loadedBook={token,key,at:Date.now()};
        set({craftingBook:book,craftingBookStatus:"ready"});
      }).catch(()=>{
        if(bookLoad?.controller===controller && get().token===token)set({craftingBookStatus:"error"});
      }).finally(()=>{
        clearTimeout(timeout);
        if(bookLoad?.controller===controller){
          bookLoad=undefined;
          if(inventoryChanged&&get().token===token)void get().loadCraftingBook(true);
        }
      });
      bookLoad={token,controller,promise};
      return promise;
    },
    craftItem: async (payload) => {
      const token = get().token;
      if (!token) return null;
      try {
        const res = await gameApi.craftItem(token, {...payload,version:get().craftingBook?.inventory_version || ""});
        if(get().token!==token)return null;
        publishSnapshot(res.snapshot);
        await get().loadCraftingBook(true);
        get().showToast(res.result.outcome === "SUCCESS"
          ? `Качество Q: ${res.result.quality_breakdown?.total_q ?? "—"}`
          : res.result.message ?? "Сборка не удалась");
        return res.result;
      } catch (err) {
        get().showToast(err instanceof Error ? err.message : "Сборка не удалась");
        window.dispatchEvent(new Event("workshop-sync"));
        await get().loadCraftingBook(true);
        return null;
      }
    },
    salvageItem: async (itemId,component=false,confirmValuable=false) => {
      const token = get().token;
      if (!token) return;
      try {
        const res = await gameApi.salvageItem(token, itemId, component, get().craftingBook?.inventory_version,confirmValuable);
        if(get().token!==token)return;
        publishSnapshot(res.snapshot);
        get().showToast(res.result.recovered_component ? "Снята деталь: "+res.result.recovered_component.name : "Предмет разобран на утиль и материалы.");
        void get().loadCraftingBook(true);
      } catch (err) {
        get().showToast(err instanceof Error ? err.message : "Нельзя разобрать предмет");
        void get().loadCraftingBook(true);
      }
    },
    transcribeRiddle: async (recipeCode) => {
      const token = get().token;
      if (!token) return;
      try {
        const res = await gameApi.transcribeRiddle(token, recipeCode);
        if(get().token!==token)return;
        publishSnapshot(res.snapshot);
        void get().loadCraftingBook(true);
        get().showToast(res.result.message || "Загадка переписана на бересту!");
      } catch (err) {
        get().showToast(err instanceof Error ? err.message : "Не удалось переписать");
      }
    },
    toggleEquip: async (itemId, equip) => {
      const token = get().token;
      if (!token) return;
      try {
        const res = await gameApi.toggleEquip(token, itemId, equip);
        if(get().token!==token)return;
        publishSnapshot(res.snapshot);
        get().showToast(equip ? "Экипировано." : "Снято в сумку.");
      } catch (err) {
        get().showToast(err instanceof Error ? err.message : "Не удалось сменить снаряжение");
      }
    },
  };
});
