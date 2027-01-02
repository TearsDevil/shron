/** ART-710 accepted standalone item derivative; no proxy or variant aliases. */
export function exactItemArt710(code:string,variant?:string,artCode?:string):string|undefined{
 if(code!=="tikh_dry_boots"||(variant&&variant!==code)||(artCode&&artCode!==code))return undefined;
 return "/assets/art710-approved/tikh_dry_boots.webp";
}
