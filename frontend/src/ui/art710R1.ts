/** ART-710-R1: newly accepted exact item illustration, not the held rig.
 * Narrowly scoped to the canonical template, never a variant/proxy hint. */
export function exactItemArt710R1(code:string,variant?:string,artCode?:string):string|undefined{
 if(code!=="ember_brand"||(variant&&variant!==code)||(artCode&&artCode!==code))return undefined;
 return "/assets/art710-r1-approved/ember_brand.webp";
}
