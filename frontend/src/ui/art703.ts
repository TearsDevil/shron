/** Exact owner-approved prior private derivatives. No new game items or flags.
 * Canonical item codes only; the two relics require explicitly disclosed
 * variants with their matching native base. An artwork hint alone never
 * discloses a relic. Existing fallback art remains available on load failure. */
const exactItems703=Object.freeze({
 smoke261:"/assets/art703-approved/smoke261.webp",
 clean_water261:"/assets/art703-approved/clean_water261.webp",
 rope261:"/assets/art703-approved/rope261.webp",
 splint261:"/assets/art703-approved/splint261.webp",
 ritual_salt261:"/assets/art703-approved/ritual_salt261.webp",
 salve261:"/assets/art703-approved/salve261.webp",
 bell277:"/assets/art703-approved/bell277.webp",
 steam277:"/assets/art703-approved/steam277.webp",
 tikh_gate_hook:"/assets/art703-approved/tikh_gate_hook.webp",
 tikh_sluice_ward:"/assets/art703-approved/tikh_sluice_ward.webp",
} as const);
export function exactItemArt703(code:string,variant?:string,artCode?:string):string|undefined{
 if(variant==="284_bell"&&(code==="amber_ward_talisman"||code===variant))return "/assets/art703-approved/284_bell.webp";
 if(variant==="284_blade"&&(code==="iron_cleaver"||code===variant))return "/assets/art703-approved/284_blade.webp";
 if((variant&&variant!==code)||(artCode&&artCode!==code))return undefined;
 return Object.hasOwn(exactItems703,code)?exactItems703[code as keyof typeof exactItems703]:undefined;
}
