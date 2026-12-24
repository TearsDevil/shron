import {clearCoop157,refreshCoop157} from "../coop157/session";
import {clearCoop156,markCoopOffline156,refreshCoop156} from "../coop156/session";
import {mapRoster154} from "../community154/mapWire";
import type {MapPresencePlayer154} from "../community154/presence";
import {isForeground136,subscribeForeground136} from "../lifecycle/foreground136";
import { create } from "zustand";
import {applyWalk,elapsedWalk,finishWalk,mergeResident,replaceResident,type WalkEvent} from "../community152/presence";
import { gameApi, type CraftResult } from "../api/client";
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
  initGame: () => Promise<void>;
  disposeGame: () => void;
  setActiveModal: (modal: ModalKind) => void;
  closeChroniclePopup: () => void;
  showToast: (text: string) => void;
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
export type Letter={id:string;seq:number;at:number;sender:string;name:string;text:string};
export const useLetters=create<{lines:Letter[]}>(()=>({lines:[]}));
export function receive(lines:Letter[]){
  const byId=new Map([...useLetters.getState().lines,...lines].map(m=>[m.id,m]));
  useLetters.setState({lines:Array.from(byId.values()).sort((a,b)=>a.seq-b.seq).slice(-50)});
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
  let bookLoad: {token:string;controller:AbortController;promise:Promise<void>} | undefined;
  let loadedBook: {token:string;key:string;at:number} | undefined;
  const bookKey=(s:HutSnapshot)=>JSON.stringify([s.hut.id,s.me.onboarding_step,
    s.rooms.find(r=>r.room_code==="cellar_1")?.stations?.workbench,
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
    const effects=new Map<string,number>();
    const walked=new Map<string,number>();
    const beforeInitial=new Set<string>();
    const rows=()=>get().liveResidents??get().snapshot?.residents??[];
    let initial=false;
    const openingSnapshot=get().snapshot;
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
          const prior=get().snapshot;
          const baseline=new Map(rows().map(r=>[r.id,r]));
          const fresh=await gameApi.getSnapshot(token,controller.signal);
          if(wsInstance!==ws||!isForeground136()||controller.signal.aborted)return;
          const changed=new Set(rows().filter(r=>baseline.get(r.id)!==r).map(r=>r.id));
          const liveResidents=syncRows(fresh.residents,id=>changed.has(id));
          if(prior===get().snapshot)set({snapshot:fresh,liveResidents});
          else set({liveResidents});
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
          if(msg.type==="LETTERS")queuedLetters=(msg.payload as {lines:Letter[]}).lines.slice(-50);
          else if(msg.type==="LETTER")queuedLetters=[...queuedLetters,msg.payload as Letter].slice(-50);
          else missed=true;
          return;
        }
        if (msg.type === "HUT_SNAPSHOT") {
          const snapshot=msg.payload as HutSnapshot;
          const liveResidents=syncRows(snapshot.residents,id=>beforeInitial.has(id));
          if(get().snapshot===openingSnapshot)set({snapshot,liveResidents});
          else set({liveResidents});
          initial=true;beforeInitial.clear();
        } else if(msg.type==="LETTERS")receive((msg.payload as {lines:Letter[]}).lines);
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
          const activity=((m.action==="floor194:open"||m.action.startsWith("floor194:open:"))?"Открыл капище":undefined)||({"floor172:unlock":"Открыл погреб","floor174:unlock":"Открыл плавильню","floor174:restore":"Восстановил горн","floor176:unlock":"Открыл чулан","floor176:credit":"Подготовил горн","floor176:restore":"Разжёг котёл","floor176:treat":"Обработал травму",craft:"Занимался ремеслом",repair:"Чинил снаряжение",heal:"Лечился",eat:"Поел",ignite:"Растопил печь",fuel:"Добавил топливо",mend_stove:"Починил печь",rest_bench:"Отдохнул",reinforce:"Укрепил дверь",build_bench:"Строил лавку",unlock:"Открыл этаж"} as Record<string,string>)[m.action]||"Пополнил ларь";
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
    initGame: async () => {
      useLetters.setState({lines:[]});
      const current = ++lifecycle;
      releaseNetwork?.(); releaseNetwork=undefined; stopSocket();
      pending?.abort();
      const attempt = pending = new AbortController();
      const timeout = window.setTimeout(() => attempt.abort(), 35000);
      bookLoad?.controller.abort(); bookLoad=undefined; loadedBook=undefined;
      set({ isLoading: true, restoring:false, error: null, craftingBook:null, craftingBookStatus:"idle", liveResidents:null, mapPresence:[], wsConnected:false, reconnecting:false });
      try {
        openTelegramFullscreen();
        const auth = await gameApi.authTelegram(attempt.signal, () => {
          if (current === lifecycle) set({restoring:true});
        });
        if (current !== lifecycle) return;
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
        const unsubscribe=subscribeForeground136(wake);
        window.addEventListener("online",wake);
        releaseNetwork=()=>{unsubscribe();window.removeEventListener("online",wake);};
        wake();
      } catch (err) {
        if (current !== lifecycle) return;
        set({
          isLoading: false,
          error: attempt.signal.aborted ? "Сервер долго не отвечает" : "Проверьте связь и откройте игру из @ShronGameBot",
        });
      } finally {
        window.clearTimeout(timeout);
        if (pending===attempt) pending=undefined;
      }
    },
    disposeGame: () => {
      clearCoop156(); clearCoop157();
      lifecycle++;
      bookLoad?.controller.abort(); bookLoad=undefined; loadedBook=undefined;
      pending?.abort();
      releaseNetwork?.();releaseNetwork=undefined;
      stopSocket();
      if(toastTimer!==null){window.clearTimeout(toastTimer);toastTimer=null;}
    },
    setActiveModal: (modal) => {
      if(get().activeModal===modal)return;
      set({ activeModal: modal });
      if (modal === "WORKBENCH") {
        void get().loadCraftingBook();
      }
    },
    closeChroniclePopup: () => set({ chroniclePopup: null }),
    showToast: (text) => {
      if (toastTimer !== null) window.clearTimeout(toastTimer);
      set({ toast: text });
      toastTimer = window.setTimeout(() => set({ toast: null }), 3400);
    },
    moveLocalCharacter: (roomLocation, posX, posY) => {
      const { token, snapshot } = get();
      if (!token || !snapshot) return;
      void gameApi.moveCharacter(token, roomLocation, posX, posY).then((position) => {
        const current = get().snapshot;
        if (!current || current.me.id !== snapshot.me.id) return;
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
        set({ snapshot: res.snapshot, activeModal: "NONE" });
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
        set({ snapshot: res.snapshot, activeModal: "NONE" });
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
        set({
          snapshot: res.snapshot,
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
        set({
          snapshot: res.snapshot,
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
        set({ snapshot: res.snapshot, activeModal: "NONE" });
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
        set({
          snapshot: res.snapshot,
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
      const promise=gameApi.getCraftingBook(token,controller.signal).then(book=>{
        if(bookLoad?.controller!==controller||get().token!==token)return;
        loadedBook={token,key,at:Date.now()};
        set({craftingBook:book,craftingBookStatus:"ready"});
      }).catch(()=>{
        if(bookLoad?.controller===controller && get().token===token)set({craftingBookStatus:"error"});
      }).finally(()=>{
        clearTimeout(timeout);
        if(bookLoad?.controller===controller)bookLoad=undefined;
      });
      bookLoad={token,controller,promise};
      return promise;
    },
    craftItem: async (payload) => {
      const token = get().token;
      if (!token) return null;
      try {
        const res = await gameApi.craftItem(token, {...payload,version:get().craftingBook?.inventory_version || ""});
        set({ snapshot: res.snapshot });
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
        set({ snapshot: res.snapshot });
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
        set({ snapshot: res.snapshot });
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
        set({ snapshot: res.snapshot });
        get().showToast(equip ? "Экипировано." : "Снято в сумку.");
      } catch (err) {
        get().showToast(err instanceof Error ? err.message : "Не удалось сменить снаряжение");
      }
    },
  };
});
