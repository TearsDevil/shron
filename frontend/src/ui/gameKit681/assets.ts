/** Existing, approved production assets only. No newly generated surfaces.
 * Source-pixel edge slices preserve corners rather than stretching a whole panel. */
export const kit681Art={
 frame:{iron:"/assets/shron219-private/ui/panel.webp",leather:"/assets/shron219-private/ui/dialog-dark.webp",wood:"/assets/shron217-private/panels/journal_backplate.webp",parchment:"/assets/shron219-private/ui/parchment.webp"},
 action:{normal:"/assets/shron220-private/ui/wood-normal.webp",pressed:"/assets/shron220-private/ui/wood-pressed.webp",disabled:"/assets/shron220-private/ui/wood-disabled.webp"},
 slot:{empty:"/assets/inventory080-private/inventory_slot_empty.webp",equipped:"/assets/inventory080-private/inventory_slot_equipped.webp",selected:"/assets/inventory080-private/inventory_slot_selected.webp",broken:"/assets/inventory080-private/item_broken_overlay.webp"},
 plate:"/assets/shron219-private/ui/nameplate.webp",
 meter:{track:"/assets/inventory080-private/item_durability_track.webp",wear:"/assets/inventory080-private/item_durability_fill.webp",health:"/assets/055/health.jpg",stamina:"/assets/055/energy.jpg"},
 badge:"/assets/inventory080-private/item_quantity_badge.webp",
} as const;
export type FrameTone681=keyof typeof kit681Art.frame;
