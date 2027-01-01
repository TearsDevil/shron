import "./combatIndicators452.css";

// COMBAT-006: only literal symbols matching current view fields. This is a
// private, optional rendering enhancement; text/IDs/authority stay unchanged.
export const art452PrivateEnabled = false;
export const indicators452 = {
  health: "assets/art452-private/i01_1_heart_bandage.webp",
  effort: "assets/art452-private/i01_2_flexed_arm.webp",
  block: "assets/art452-private/i01_4_round_shield.webp",
  deck: "assets/art452-private/i02_1_deck_stack.webp",
  hand: "assets/art452-private/i02_3_hand_card.webp",
  journal: "assets/art452-private/i10_6_open_book.webp",
} as const;
export type Indicator452Kind = keyof typeof indicators452;
export function Indicator452({kind}:{kind:Indicator452Kind}) {
  if (!art452PrivateEnabled) return null;
  return <img className="combat-indicator452" data-indicator452={kind} src={import.meta.env.BASE_URL+indicators452[kind]} loading="lazy" decoding="async" alt="" aria-hidden="true" onError={e=>{ e.currentTarget.hidden=true; }}/>
}
