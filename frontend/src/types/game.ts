export type HutPhase = "DAY" | "NIGHT";
export type TraitKey = "DARING" | "FOLKSY" | "CAUTIOUS" | "SEER";
export type HotspotId = "stove" | "door" | "chest" | "hatch" | "workbench" | "tunnel";

export interface InventoryItem {
  id: string;
  template_code: string;
  name: string;
  category: string;
  quantity: number;
  quality_score?: number;
  rarity?: string;
}

export interface ResidentSummary {
  id: string;
  name: string;
  avatar_variant: number;
  room_location: string;
  pos_x: number;
  pos_y: number;
  has_chill: boolean;
}
