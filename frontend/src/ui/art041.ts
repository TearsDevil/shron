/** SHR-ART-041 source acceptance: only exact approved standalone cells.
 * This registry is not an inventory or gameplay catalogue. Call after the
 * existing specific/variant art resolutions, before legacy D5. A distinct
 * variant or artwork hint must retain its own canonical rendering. Never
 * call this with a proxy/alias or automatically resolved base silhouette.
 * Existing rags is deliberately unchanged in Artwork.tsx. */
const itemPaths041=Object.freeze({
 smith_hammer:"/assets/art041-approved/smith_hammer.webp",
 hide_coat:"/assets/art041-approved/hide_coat.webp",
 iron_cleaver:"/assets/art041-approved/iron_cleaver.webp",
 field_wrap:"/assets/art041-approved/field_wrap.webp",
 antivenom:"/assets/art041-approved/antivenom.webp",
 tonic:"/assets/art041-approved/tonic.webp",
 whetstone_strap:"/assets/art041-approved/whetstone_strap.webp",
 hunter_spear:"/assets/art041-approved/hunter_spear.webp",
 dried_catch:"/assets/art041-approved/dried_catch.webp",
 bone_hook:"/assets/art041-approved/bone_hook.webp",
 wolf_sinew:"/assets/art041-approved/wolf_sinew.webp",
 marsh_slime:"/assets/art041-approved/marsh_slime.webp",
} as const);
export function exactItemArt041(templateCode:string,variant?:string,artCode?:string):string|undefined{
 if((variant&&variant!==templateCode)||(artCode&&artCode!==templateCode))return undefined;
 return Object.hasOwn(itemPaths041,templateCode)?itemPaths041[templateCode as keyof typeof itemPaths041]:undefined;
}
/** Actual existing Workshop160 station identifiers, not template_code values. */
const stationPaths041=Object.freeze({
 anvil:"/assets/art041-approved/ws_forge.webp",
 grindstone:"/assets/art041-approved/ws_repair.webp",
 tools:"/assets/art041-approved/ws_salvage.webp",
 leather:"/assets/art041-approved/ws_leatherwork.webp",
 materials:"/assets/art041-approved/ui_supplies.webp",
 book:"/assets/art041-approved/ui_recipes.webp",
} as const);
export function stationArt041(stationId:string):string|undefined{
 return Object.hasOwn(stationPaths041,stationId)?stationPaths041[stationId as keyof typeof stationPaths041]:undefined;
}
