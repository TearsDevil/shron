import { create } from "zustand";
import { gameApi } from "../api/client";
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
  isLoading: boolean;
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
  loadCraftingBook: () => Promise<void>;
  craftItem: (payload: {
    base_item_id: string;
    binding_item_id: string | null;
    working_part_item_id: string | null;
    catalyst_item_id: string | null;
  }) => Promise<void>;
  salvageItem: (itemId: string) => Promise<void>;
  transcribeRiddle: (recipeCode: string) => Promise<void>;
  toggleEquip: (itemId: string, equip: boolean) => Promise<void>;
}
let wsInstance: WebSocket | null = null;
let reconnectTimer: number | null = null;
let toastTimer: number | null = null;
let heartbeat: number | undefined;
let lifecycle = 0;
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
  const connectWs = (hutId: string, token: string) => {
    if (wsInstance) {
      wsInstance.onclose = null;
      wsInstance.close();
      wsInstance = null;
    }
    if (reconnectTimer !== null) {
      window.clearTimeout(reconnectTimer);
      reconnectTimer = null;
    }
    const ws = new WebSocket(buildWsUrl(hutId), ["shron", token]);
    wsInstance = ws;
    ws.onopen = () => {
      if (wsInstance !== ws) return;
      set({ wsConnected: true });
      heartbeat = window.setInterval(() => {
        if (ws.readyState === WebSocket.OPEN) ws.send(JSON.stringify({ type: "PING" }));
      }, 15000);
    };
    ws.onmessage = (ev) => {
      try {
        if (wsInstance !== ws) return;
        const msg = JSON.parse(String(ev.data)) as { type: string; payload: unknown };
        if (msg.type === "HUT_SNAPSHOT") {
          set({ snapshot: msg.payload as HutSnapshot });
        } else if (msg.type !== "PONG") {
          void gameApi.getSnapshot(token).then((snapshot) => {
            if (wsInstance === ws) set({ snapshot });
          }).catch(() => {});
        }
      } catch {
        // Игнорируем некорректные фреймы
      }
    };
    ws.onclose = () => {
      if (wsInstance === ws) {
        wsInstance = null;
        window.clearInterval(heartbeat);
        set({ wsConnected: false });
        reconnectTimer = window.setTimeout(() => connectWs(hutId, token), 2500);
      }
    };
  };
  return {
    token: null,
    snapshot: null,
    craftingBook: null,
    isLoading: true,
    error: null,
    activeModal: "NONE",
    toast: null,
    chroniclePopup: null,
    wsConnected: false,
    initGame: async () => {
      const current = ++lifecycle;
      openTelegramFullscreen();
      set({ isLoading: true, error: null });
      try {
        const auth = await gameApi.authTelegram();
        if (current !== lifecycle) return;
        set({
          token: auth.access_token,
          snapshot: auth.snapshot,
          isLoading: false,
        });
        connectWs(auth.snapshot.hut.id, auth.access_token);
        if (auth.snapshot.me.onboarding_step === 0 && auth.snapshot.onboarding_narrative) {
          set({
            chroniclePopup: {
              title: "Пробуждение в холодной избе",
              body: auth.snapshot.onboarding_narrative,
            },
          });
        }
      } catch (err) {
        if (current !== lifecycle) return;
        set({
          isLoading: false,
          error: err instanceof Error ? err.message : "Не удалось войти в избу",
        });
      }
    },
    disposeGame: () => {
      lifecycle++;
      window.clearInterval(heartbeat);
      if (reconnectTimer !== null) {
        window.clearTimeout(reconnectTimer);
        reconnectTimer = null;
      }
      if (wsInstance) {
        wsInstance.onclose = null;
        wsInstance.close();
        wsInstance = null;
      }
    },
    setActiveModal: (modal) => {
      set({ activeModal: modal });
      if (modal === "WORKBENCH" || modal === "CHRONICLE") {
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
    loadCraftingBook: async () => {
      const token = get().token;
      if (!token) return;
      try {
        const book = await gameApi.getCraftingBook(token);
        set({ craftingBook: book });
      } catch {
        // Книга обновится при следующем открытии
      }
    },
    craftItem: async (payload) => {
      const token = get().token;
      if (!token) return;
      try {
        const res = await gameApi.craftItem(token, payload);
        set({ snapshot: res.snapshot });
        void get().loadCraftingBook();
        get().showToast(res.result.outcome === "SUCCESS"
          ? `Качество Q: ${res.result.quality_breakdown?.total_q ?? "—"}`
          : res.result.message ?? "Сборка не удалась");
      } catch (err) {
        get().showToast(err instanceof Error ? err.message : "Сборка не удалась");
      }
    },
    salvageItem: async (itemId) => {
      const token = get().token;
      if (!token) return;
      try {
        const res = await gameApi.salvageItem(token, itemId);
        set({ snapshot: res.snapshot });
        get().showToast("Предмет разобран на утиль и материалы.");
      } catch (err) {
        get().showToast(err instanceof Error ? err.message : "Нельзя разобрать предмет");
      }
    },
    transcribeRiddle: async (recipeCode) => {
      const token = get().token;
      if (!token) return;
      try {
        const res = await gameApi.transcribeRiddle(token, recipeCode);
        set({ snapshot: res.snapshot });
        void get().loadCraftingBook();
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
