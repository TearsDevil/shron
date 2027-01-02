import {startGameplayWrite702} from "../lifecycle/gameWrites702";
import {beginRequest223,stampResponse223} from "../store/snapshot223";
import {cue} from "../audio/mixer";
import type { CraftingBook, HutSnapshot, InventoryItem, NightDuty, TraitCode, TunnelAction } from "../types/game";
import { telegramWebApp } from "../telegram";

type Mutation<T> = { result: T; snapshot: HutSnapshot };
type CraftRequest = {
  version:string;
  base_item_id: string;
  binding_item_id: string | null;
  working_part_item_id: string | null;
  catalyst_item_id: string | null;
};
export type CraftResult = {
  outcome: "SUCCESS" | "FAILED";
  lost_materials?: readonly string[];
  message?: string;
  quality_breakdown?: { total_q: number };
  item?: InventoryItem;
};
const base = (import.meta.env.VITE_API_URL ?? (import.meta.env.DEV ? "/api" : "")).replace(/\/$/, "");

export class ApiResponseError extends Error {
  constructor(message:string, readonly status:number){super(message);this.name="ApiResponseError";}
}

export async function request<T>(path: string, token?: string, body?: object, signal?:AbortSignal, received?:()=>void): Promise<T> {
  const stamp=beginRequest223(token,!!body);
  const headers = new Headers();
  if (token) headers.set("Authorization", `Bearer ${token}`);
  if (body) headers.set("Content-Type", "application/json");
  const done=body?startGameplayWrite702():undefined;
  try{
  const response = await fetch(base + path, {
    signal,
    ...(token&&!body?{cache:"no-store" as const}:{}),
    method: body ? "POST" : "GET",
    headers,
    body: body ? JSON.stringify(body) : undefined,
  });
  if (!response.ok) {
    if(body && response.status===409)cue("ui-error");
    const failure = await response.json().catch(() => null);
    throw new ApiResponseError(typeof failure?.detail === "string" ? failure.detail : `Ошибка сервера (${response.status})`,response.status);
  }
  received?.();
  const result=await response.json() as T;
  stampResponse223(result,stamp);
  const effects:Record<string,string>={"/crafting/craft":"craft-complete","/crafting/equip":"ui-equip",
    "/crafting/maintain":"item-repair","/crafting/use":"combat-heal","/night/raid":"story-siege-horn",
    "/hut/peddler/trade":"coins-receive"};
  if(body && effects[path])cue(effects[path]);
  return result;
  }finally{done?.();}
}

function onboarding<T>(action: string, token: string, body = {}) {
  return request<Mutation<T>>(`/hut/onboarding/${action}`, token, body);
}

export const gameApi = {
  authTelegram: (signal?: AbortSignal, received?: () => void) => {
    const init_data = telegramWebApp()?.initData;
    if (!init_data && !import.meta.env.DEV) {
      throw new Error("Откройте игру кнопкой «Играть» в @ShronGameBot.");
    }
    return request<{ access_token: string; snapshot: HutSnapshot }>(
      "/auth/telegram", undefined, init_data ? { init_data, campaign_protocol:228 } : { dev_tg_id: 100001, campaign_protocol:228 }, signal, received,
    );
  },
  getSnapshot: (token: string, signal?:AbortSignal) => request<HutSnapshot>("/hut/snapshot", token, undefined, signal),
  moveCharacter: (token: string, room_location: string, pos_x: number, pos_y: number) =>
    request<{ room_location: string; pos_x: number; pos_y: number }>("/hut/move", token, {
      room_location, pos_x, pos_y,
    }),
  stokeStove: (token: string, choice: TraitCode) => onboarding("stoke-stove", token, { choice }),
  startScout: (token: string) => onboarding("start-scout", token),
  claimScout: (token: string) => onboarding<{
    incident_text: string;
    loot: { name: string; quantity: number }[];
  }>("claim-scout", token),
  unlockHatch: (token: string) => onboarding<{ unlock_text: string }>("unlock-hatch", token),
  firstCraft: (token: string) => onboarding<{ item_name: string }>("first-craft", token),
  contributeCommunity: (token: string, target: "DOOR" | "BUTCHERY") =>
    onboarding<{ completion_text: string }>("contribute", token, { target }),
  trade: (token: string, template_code: string, expected_day: number, expected_stock: number) =>
    request<Mutation<{ message: string }>>("/hut/peddler/trade", token, { template_code, expected_day, expected_stock }),
  nightDuty: (token: string, duty: NightDuty, day?:number, revision?:number) =>
    request<Mutation<{ duty_label: string }>>("/night/duty", token, { duty, ...(day===undefined?{}:{day,revision}) }),
  tunnel: (token: string, action: TunnelAction, day?:number, operation_id?:string) =>
    request<Mutation<{ narrative: string }>>("/night/tunnel", token, { action,...(day===undefined?{}:{day,operation_id}) }),
  raidMagicQuote: (token:string) => request<{offer:{itemId:string;code:string;label:string}|null}>("/night/raid-magic",token),
  raidReady: (token: string, ready: boolean, magic?:{itemId:string;code:string}) =>
    request<Mutation<{ ready: boolean }>>("/night/raid-ready", token, { ready,...(magic?{magicItemId:magic.itemId,magicCode:magic.code}:{}) }),
  raid: (token: string, boss_code: string, participant_char_ids: string[], operation_id?:string) =>
    request<Mutation<{ chronicle_pages: string[] }>>("/night/raid", token, { boss_code, participant_char_ids, ...(operation_id?{operation_id}:{}) }),
  getCraftingBook: (token: string, signal?:AbortSignal) => request<CraftingBook>("/crafting/book", token, undefined, signal),
  craftItem: (token: string, body: CraftRequest) => request<Mutation<CraftResult>>("/crafting/craft", token, body),
  salvageItem: (token: string, item_id: string, component=false, version?:string, confirm_valuable=false) =>
    request<Mutation<{recovered_component?:{name:string}}>>("/crafting/salvage", token, { item_id,component,version,confirm_valuable }),
  prepareProvisions: (token:string, recipe_id:string, version:string) =>
    request<Mutation<{items:InventoryItem[]}>>("/crafting/provisions",token,{recipe_id,version}),
  transcribeRiddle: (token: string, recipe_code: string) =>
    request<Mutation<{ message?: string }>>("/crafting/transcribe", token, { recipe_code }),
  toggleEquip: (token: string, item_id: string, equip: boolean) =>
    request<Mutation<unknown>>("/crafting/equip", token, { item_id, equip }),
};
