/** SHR-ART-707: six reviewed exact standalone cells. No alias, inferred
 * variant, or artwork hint can select a different item. HOLD boots/staff
 * remain absent; no equipment rig or gameplay rules changed. */
const item707=Object.freeze({
 tikh_alder:"/assets/art707-approved/tikh_alder.webp",
 tikh_iron:"/assets/art707-approved/tikh_iron.webp",
 tikh_wax:"/assets/art707-approved/tikh_wax.webp",
 wire:"/assets/art707-approved/wire.webp",
 cudgel_binding266:"/assets/art707-approved/cudgel_binding266.webp",
 riddle_night_ward:"/assets/art707-approved/riddle_night_ward.webp",
} as const);
export function exactItemArt707(code:string,variant?:string,artCode?:string):string|undefined{
 if((variant&&variant!==code)||(artCode&&artCode!==code))return undefined;
 return Object.hasOwn(item707,code)?item707[code as keyof typeof item707]:undefined;
}
