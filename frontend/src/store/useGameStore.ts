import {isForeground136,subscribeForeground136} from "../lifecycle/foreground136";
import { create } from "zustand";
import { gameApi, type CraftResult } from "../api/client";
import { openTelegramFullscreen } from "../telegram";
import type {
  CraftingBook,
  HutSnapshot,
  ModalKind,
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
  salvageItem: (itemId: string, component?:boolean) => Promise<void>;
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
  };
  const connectWs = (hutId: string, token: string) => {
    if(!isForeground136()||!navigator.onLine)return;
    stopSocket();
    const ws = new WebSocket(buildWsUrl(hutId), ["shron", token]);
    wsInstance = ws;
    let heartbeat:number|undefined;
    let read:AbortController|undefined;
    let queuedLetters:Letter[]=[];
    const effects=new Map<string,number>();
    const clearEffects=()=>{
      for(const id of effects.values())window.clearTimeout(id);
      effects.clear();
    };
    const clearJobs=()=>{read?.abort();read=undefined;window.clearInterval(heartbeat);heartbeat=undefined;clearEffects();};
    const later=(key:string,action:()=>void,ms:number)=>{
      window.clearTimeout(effects.get(key));
      effects.set(key,window.setTimeout(()=>{effects.delete(key);action();},ms));
    };
    const ping=()=>{
      if(wsInstance===ws&&ws.readyState===WebSocket.OPEN)ws.send(JSON.stringify({type:"PING",hidden:!isForeground136()}));
    };
    const heartbeatStart=()=>{
      window.clearInterval(heartbeat);
      ping();
      if(isForeground136())heartbeat=window.setInterval(ping,15000);
    };
    ws.onopen = () => {
      if (wsInstance !== ws) return;
      set({ wsConnected: true, reconnecting:false });
      heartbeatStart();
    };
    let again=false,missed=false;
    const refresh=async()=>{
      if(!isForeground136()||wsInstance!==ws)return;
      if(read){again=true;return;}
      const controller=read=new AbortController();
      const timeout=window.setTimeout(()=>controller.abort(),6000);
      try{
        // Coalesce a burst into one read and at most one catch-up, not an unbounded retry loop.
        for(let attempt=0;attempt<2;attempt++){
          again=false;
          const prior=get().snapshot;
          const fresh=await gameApi.getSnapshot(token,controller.signal);
          if(wsInstance!==ws||!isForeground136()||controller.signal.aborted)return;
          if(prior!==get().snapshot){if(attempt===0)continue;return;}
          const residentById=new Map(prior?.residents.map(r=>[r.id,r]));
          fresh.residents=fresh.residents.map(r=>{
            const old=residentById.get(r.id);
            if(!old||!r.is_online||!r.in_home)return r;
            if(old.walk && old.walk.rev===(r.motion_rev??0))return old;
            return {...r,activity:old.activity};
          });
          set({snapshot:fresh});
          if(!again)break;
        }
      }catch{/* Do not close a healthy socket just because an HTTP snapshot failed. */}
      finally{window.clearTimeout(timeout);if(read===controller)read=undefined;}
    };
    const activity=()=>{
      if(!isForeground136()){
        missed ||= Boolean(read||effects.size);
        ping();clearJobs();
      }else if(ws.readyState===WebSocket.OPEN){
        heartbeatStart();
        if(queuedLetters.length){receive(queuedLetters);queuedLetters=[];}
        if(missed){missed=false;void refresh();}
      }
    };
    const unsubscribe=subscribeForeground136(activity);
    releaseSocket=()=>{unsubscribe();clearJobs();};
    const patch=(id:string,fn:(r:HutSnapshot["residents"][number])=>HutSnapshot["residents"][number])=>{
      const snapshot=get().snapshot;
      if(wsInstance===ws && snapshot)set({snapshot:{...snapshot,residents:snapshot.residents.map(r=>r.id===id?fn(r):r)}});
    };
    ws.onmessage = (ev) => {
      try {
        if(wsInstance!==ws)return;
        const msg = JSON.parse(String(ev.data)) as { type: string; payload: unknown };
        if(!isForeground136()){
          // Preserve letters received during a short minimize without rendering
          // them or forcing a reconnect. Longer pauses reload server history.
          if(msg.type==="LETTERS")queuedLetters=(msg.payload as {lines:Letter[]}).lines.slice(-50);
          else if(msg.type==="LETTER")queuedLetters=[...queuedLetters,msg.payload as Letter].slice(-50);
          else missed ||= msg.type!=="PONG";
          return;
        }
        if (msg.type === "HUT_SNAPSHOT") {
          set({ snapshot: msg.payload as HutSnapshot });
        } else if(msg.type==="LETTERS")receive((msg.payload as {lines:Letter[]}).lines);
        else if(msg.type==="LETTER")receive([msg.payload as Letter]);
        else if(msg.type==="PRESENCE"){
          const m=msg.payload as {id:string;away:boolean};
          patch(m.id,r=>({...r,away:m.away}));
        }
        else if(msg.type==="WALK"){
          const m=msg.payload as {id:string;from:string;room:string;end:[number,number];path:[number,number][];rev:number;ms:number;action:string};
          if(!get().snapshot?.residents.some(r=>r.id===m.id&&r.is_online&&r.in_home)){void refresh();return}
          patch(m.id,r=>(r.motion_rev??-1)>=m.rev?r:{...r,activity:undefined,motion_rev:m.rev,room_location:m.from,walk:m});
          if(m.action==="bed")later(m.id+":bed",()=>patch(m.id,r=>r.motion_rev===m.rev?{...r,activity:undefined}:r),m.ms+4000);
          later(m.id+":walk",()=>patch(m.id,r=>r.walk?.rev!==m.rev?r:{...r,walk:undefined,
            room_location:m.room,pos_x:m.end[0]/540,pos_y:m.end[1]/960,
            activity:({bed:"Отдохнул",bench:"У верстака",stove:"У печи",chest:"У ларя",door:"У двери"} as Record<string,string>)[m.action]}),m.ms);
        }else if(msg.type==="ACTIVITY"){
          const m=msg.payload as {id:string;action:string};
          const activity=({craft:"Занимался ремеслом",repair:"Чинил снаряжение",heal:"Лечился",eat:"Поел",ignite:"Растопил печь",fuel:"Добавил топливо",mend_stove:"Починил печь",rest_bench:"Отдохнул",reinforce:"Укрепил дверь",build_bench:"Строил лавку",unlock:"Открыл этаж"} as Record<string,string>)[m.action]||"Пополнил ларь";
          patch(m.id,r=>({...r,activity}));
          later(m.id+":activity",()=>patch(m.id,r=>r.activity===activity?{...r,activity:undefined}:r),4000);
        }else if(msg.type!=="PONG")void refresh();
      } catch {
        // Игнорируем некорректные фреймы
      }
    };
    ws.onclose = () => {
      if (wsInstance === ws) {
        wsInstance = null;
        releaseSocket?.();releaseSocket=undefined;
        const current=get().snapshot;
        if(current)set({snapshot:{...current,residents:current.residents.map(r=>({...r,is_online:false,walk:undefined}))}});
        set({ wsConnected: false, reconnecting:true });
        if(isForeground136()&&navigator.onLine)reconnectTimer = window.setTimeout(() => {reconnectTimer=null;connectWs(hutId,token);}, 2500);
      }
    };
  };
  return {
    token: null,
    snapshot: null,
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
      set({ isLoading: true, restoring:false, error: null, craftingBook:null, craftingBookStatus:"idle" });
      try {
        openTelegramFullscreen();
        const auth = await gameApi.authTelegram(attempt.signal, () => {
          if (current === lifecycle) set({restoring:true});
        });
        if (current !== lifecycle) return;
        set({
          token: auth.access_token,
          snapshot: auth.snapshot,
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
      if (modal === "BAG" || modal === "WORKBENCH") {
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
    salvageItem: async (itemId,component=false) => {
      const token = get().token;
      if (!token) return;
      try {
        const res = await gameApi.salvageItem(token, itemId, component, get().craftingBook?.inventory_version);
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
