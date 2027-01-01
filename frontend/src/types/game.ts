import type {BuffyProjection245} from "../game/buffy245Model";
import type {Hero179dKit} from "../combat061/hero179d";
import type {SparksState153} from "../sparks153/model";
export type NightDuty = "DOOR_TRAPS" | "WATCH_GUARD" | "HEARTH_MEDIC" | "SLEEP";
export type TunnelAction = "FORAGE_NIGHT" | "SABOTAGE_LEADER";
export type DayPhase = "DAY" | "NIGHT";
export type TraitCode = "DARING" | "FOLKSY" | "CAUTIOUS" | "SEER";
export type ItemCategory =
  | "RESOURCE"
  | "WEAPON"
  | "ARMOR"
  | "TOOL"
  | "CONSUMABLE"
  | "RIDDLE"
  | "QUEST";
// Keep persisted legacy rarity independent of the seven visible value tiers.
export type ItemRarity = "TRASH" | "COMMON" | "FINE" | "ENCHANTED" | "MYTHIC";
export type DisplayRarity = "TRASH" | "COMMON" | "UNCOMMON" | "RARE" | "EPIC" | "LEGENDARY" | "MYTHIC" | "RELIC";
export type Trait169 = {id:string;name:string;description?:string;effect:string;condition:string;limit?:string;drawback?:string|null};
export interface Equipment160 {
  trait169?: Trait169;
  relic252?: {phase:string;uses:number;history:string;source:string;active:boolean;price?:string;return?:string};
  id: string;
  history?: string;
  source?: string;
  unique?: boolean;
  protected?: boolean;
  repair_cost?: Record<string,number>;
  rarity?: DisplayRarity;
  properties?: Record<string,number> | string[];
  art_code?: string;
}
export type ModalKind =
  | "NONE"
  | "STOVE"
  | "MAP"
  | "WORKBENCH"
  | "PERSONAL_STORAGE612"
  | "BAG"
  | "CHEST"
  | "COMMUNITY"
  | "CHRONICLE"
  | "COMMUNITY_CHRONICLE"
  | "CHARACTER201"
  | "TALE201";
export interface InventoryItem {
  buffyNeedle245?: boolean;
  id: string;
  template_code: string;
  category: ItemCategory;
  quantity: number;
  equipped_slot: string | null;
  equip_slot?: string | null;
  expedition_item?: boolean;
  salvage_policy?: "ordinary"|"valuable"|"protected";
  repair_cost?: Record<string,number>;
  durability: number;
  max_durability: number;
  quality_score: number;
  rarity: ItemRarity;
  display_rarity?: DisplayRarity;
  art_code?: string;
  /** Earned appearance from the authenticated item projection, not manufacturing rarity. */
  cudgelAppearance267?: "base"|"bound"|"donor";
  heldAppearance274?: "base"|"bound"|"donor";
  equipment160?: Equipment160;
  name: string;
  genetics: {
    custom_name?: string;
    equipment160?: string;
    relic209Binding?:string;
    huntTrophy?: string;
    materials?: string[];
    stats?: Record<string, number>;
    perks?: Array<{ code: string; name: string; modifiers?: Record<string, number> }>;
    active_skill?: { code: string; name?: string } | null;
    stamina_restore?: number;
  };
}
export type ResidentWalk = {
  path:[number,number][];ms:number;rev:number;startedAt:number;
  room:string;end:[number,number];action:string;
};
export interface ResidentPublic {
  in_home?:boolean;
  away?:boolean;
  on_road?:boolean;
  motion_rev?:number;
  sleeping251?:boolean;
  walk?:ResidentWalk;
  activity?:string;
  id: string;
  name: string;
  appearance?: { preset?: string; customized?: boolean; hairstyle?: string; clothing?: string; headgear?: string };
  equipment?: {slot:string;template_code:string}[];
  /** Existing hut wire, equipped-only, canonical art projection. Omitted
   * for legacy/unsupported/away-road identities: don't infer from icons. */
  visual182?: Hero179dKit;
  gender?: "MALE" | "FEMALE";
  avatar_variant: number;
  room_location: string;
  pos_x: number;
  pos_y: number;
  status: "IDLE" | "EXPEDITION" | "TUNNEL_NIGHT" | "CRAFTING" | "RAID" | "INFIRMARY";
  night_duty: NightDuty;
  has_chill: boolean;
  spirit153?: boolean;
  is_online: boolean;
}
export interface ProfessionProgress132 {
  id: string;
  name: string;
  rank: number;
  xp: number;
  base: number;
  target: number | null;
  stage: string;
  benefit: string;
}
export interface CharacterSelf extends ResidentPublic {
  fate201_enabled?: boolean;
  /** Server ledger summary, never derived from a stale local XP estimate. */
  fate230_progress?: {level:number;xp:number;earned:number;unspent:number;guideSeen:boolean};
  /** Already observed names only. */
  fate230_knownTales?: {id:string;title:string}[];
  /** Only observed invitations and pre-existing saved tales, not a future catalogue. */
  fate215_discovery?: boolean;
  fate215_known?: number;
  /** Actual server curse effects, not a change of owned items or canonical identity. */
  weapon_disabled?: boolean;
  appearance_cursed?: boolean;
  fate201_tale_active?: boolean;
  /** Authoritative active linked road captivity, not the last return receipt. */
  fate201_custody286?: boolean;
  fate201_tale_saved?: boolean;
  fate209_enabled?: boolean;
  fate212_enabled?: boolean;
  legacyAppearance211a?: boolean;
  sparks153?:SparksState153;
  professions132?: ProfessionProgress132[];
  hp: number;
  max_hp: number;
  stamina: number;
  max_stamina: number;
  onboarding_step: number;
  expedition_ends_at: string | null;
  skills: Record<string, { level: number; exp: number }>;
  traits: Record<TraitCode, number>;
  unlocked_recipes: string[];
  biography_log: Array<{ ts: string; text: string; clueId?: string }>;
  inventory: InventoryItem[];
}
export interface HutRoomState {
  room_code: string;
  name: string;
  is_unlocked: boolean;
  unlock_progress: Record<string, number>;
  stations: Record<string, number>;
}
export interface PeddlerOffer168 {
  name: string; stock: number; price_code: string; price_qty: number;
  category?: "materials"|"provisions"|"blueprints"|"rare"|"equipment";
  region?: "home"|"mire"|"ridge";
  kind?: "basic"|"rotating"|"regional"|"rare"|"trust";
  rare?: boolean; locked_reason?: string | null; quantity?: number;
  reward_category?: ItemCategory;
  owned?: number; description?: string; purpose?: string; rarity?: string;
  item?: {category?: ItemCategory; slot?: string | null; stats?: Record<string,number>; rarity?: string; art_code?: string; durability?: number; description?: string; purpose?: string; trait169?: Trait169};
}
export interface NeedState170 {
  enabled:boolean;
  event:null|{id:string;code:string;title:string;description:string;cause:string;npc:string;npcLine:string;status:"active"|"success"|"partial"|"failed";deadline:number;
    needs:{code:string;name:string;target:number;collected:number;owned:number;mine:number}[];
    participants:{id:string;name:string;quantity:number}[];myContribution:number;activeCount:number;
    successText:string;partialText:string;failureText:string;reward:{eligible:boolean;claimed:boolean;text:string};effect:null|{text:string;until:number}};
  nextAt:number|null;serverTime:number;canContribute:boolean;reason:string;pendingRewards?:{eventId:string;title:string;text:string}[];
}
export interface SiegeWave226 {
  hour:number; enemy:string; active:number; scores:Record<string,number>; defense:number; threat:number;
  held:boolean; damage:number; doorBefore:number; doorAfter:number; sabotage?:Record<string,number>; sabotagePercent?:number; resolvedAt?:string;
  personal?:Record<string,{role:NightDuty;power:number;rewards:Record<string,number>;xp:number;practice?:number;jackpot?:boolean;equipment?:string;event?:string}>;
}
export interface SiegeMorning226 {
  day:number; result:"held"|"strained"|"unattended"|"raids"; waves:SiegeWave226[]; missingHours:number[];
  participants:{id:string;name:string;role:NightDuty;given:number;fuel:number;repair:number;spent:Record<string,number>;score:number;sabotage?:number;rewards?:Record<string,number>;xp?:number;roleWaves?:Partial<Record<NightDuty,number>>;practice?:number;equipment?:string[];events?:string[];buffy245?:string[]}[];
  spent:Record<string,number>; damage:number; protected:number;
  raids:{boss:string;victory:boolean;members:string[]}[];
}
export interface NightEvent230 {
  id:string;title:string;text:string;choices:{id:string;label:string}[];
}
export interface NightEventReceipt230 {
  id:string;title:string;text:string;changes:Record<string,number>;xp:number;hpDelta?:number;
}
export interface Night226 {
  day:number; role:NightDuty; canPrepare:boolean; given:number; fuel:number; repair:number;
  waves:SiegeWave226[]; morning:SiegeMorning226|null;
  nextWave?:{day:number;hour:number;when:string}|null;
  pendingEvents?:NightEvent230[];eventReceipts?:NightEventReceipt230[];
  rewardNames?:Record<string,string>;rewardsEnabled?:boolean;
  missedNight?:{day:number;missingHours:number[]}|null;clockPaused?:boolean;
  community:{day:number;activeHuts:number;watchHuts:number;heldHuts:number;activePeople:number;raidVictories:number}|null;
}
export interface HutState {
  art348?:boolean;
  id: string;
  name: string;
  phase: DayPhase;
  day_number: number;
  season_chapter: number;
  door_hp: number;
  door_max_hp: number;
  max_players: number;
  hearth?: {reinforced347?:boolean;state:"cold"|"prepared"|"burning"|"dying"|"damaged";intensity?:"cold"|"prepared"|"strong"|"normal"|"weak"|"burning"|"dying"|"damaged";seconds:number;refresh:number;bonus:number;cost:number;sleepSeconds?:number;sleepThermal?:boolean;repairNeeded?:boolean;firesUntilRepair?:number;fuelOptions?:{action:string;material:string;qty:number;available:number;label:string}[]};
  shared_storage: Record<string, number>;
  bulk_deposit_materials?: Record<string,number>;
  peddler_stock: Record<string, PeddlerOffer168>;
  night226?:Night226|null;
  buffy245?:BuffyProjection245|null;
  needs170?: {enabled?:boolean;active:boolean;title:string|null;id?:string|null;remaining?:Record<string,number>};
  msk_countdown?: string;
  next_floor?:{id?:string;name:string;cost:Record<string,number>};
  floor172_enabled?:boolean;
  floor174_enabled?:boolean;
  floor176_enabled?:boolean;
  floor194_enabled?:boolean;
  short_graveyard_176?:boolean;
  short_mire_174?:boolean;
  allowance?:{reserve:number;available:number;reason:string;day:string};
  world_flags: { repairs053?:Record<string,number>; ledger053?:{line:string;delta:Record<string,number>}[]; bench_parts?:number; gifts?:Record<string,number>; chronicle?:string[]; community_rev?:number; community_note?:string; raid_ready?: Record<string, number> };
}
export interface HutSnapshot {
  wisdom266Enabled?: boolean;
  wisdom266Trigger?: string;
  cudgel266Enabled?: boolean;
  preparation261Enabled?: boolean;
  serverTime?: number;
  hut: HutState;
  rooms: HutRoomState[];
  me: CharacterSelf;
  residents: ResidentPublic[];
  onboarding_narrative?: string;
}
export interface WorkshopPart {code:string;name:string;quantity:number}
export interface WorkshopPatch extends WorkshopPart {target:number;guided:boolean}
export interface WorkshopRecipe {
  materialOutput?: boolean;
  floor172?: string | null;
  floor174?: string | null;
  practice132?:{name:string;xp:number};
  id:string;name:string;output:string;outputName:string;quantity:number;stats:Record<string,number>;
  cost:(WorkshopPart & {have:number})[];lock:string|null;resident:string|null;ready:boolean;
}
export interface CraftingBook {
  workshop125?:{
    recipes:WorkshopRecipe[]; patches:Record<string,WorkshopPatch>; salvage:Record<string,WorkshopPart>;
    materials:Record<string,{source:string|null;uses:string[];repair:boolean}>;
  };
  worn_stats161?:Record<string,Record<string,number>>;
  inventory_version:string; jobs:{id:string;name:string;rank:number;xp:number;target:number|null;next:string}[];
  catalog:{preview161?:{rarities:string[];stats:Record<string,{minimum:number;maximum:number}>;durability:{minimum:number;maximum:number};perks:string[];active_skills:boolean};
    forecast:{key:string;minimum:number;maximum:number}|null;
    enhanced:{key:string;minimum:number;maximum:number}|null;name:string;code:string;job:string;need:number;level:number;parts:string[];
    slots:(string|null)[];low:number;high:number;catLow:number;catHigh:number;
    stats:Record<string,number>;slot:string|null;cost:string[]}[];
  unlocked_recipes: Array<{ recipe_code: string; name: string }>;
  riddles: Array<{
    item_id: string;
    recipe_code: string;
    title: string;
    folklore_text: string;
    is_solved: boolean;
  }>;
}
