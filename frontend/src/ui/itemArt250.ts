/** Exact private candidate icon identities. Real variant/base wins, never the
 * optional art_code hint or a manufactured filename. Keep canonical rig art. */
export const itemBases250=Object.freeze({
 "160_gate_knocker":"spiked_club","160_last_thaw":"amber_ward_talisman",
 "160_quiet_step":"bast_lapti","160_reed_coat":"hide_coat",
 "160_second_voice":"bark_sign","160_third_rooster":"bark_buckler",
 "250_axe":"iron_cleaver","250_boots":"marsh_boots","250_shield":"bark_buckler","250_ward":"amber_ward_talisman",
} as const);
export type ItemCode250=keyof typeof itemBases250;
function known250(code:string|undefined):code is ItemCode250 {
 return !!code&&Object.hasOwn(itemBases250,code);
}
export function itemCode250(code:string,variant?:string):ItemCode250|undefined{
 if(known250(code))return code;
 if(known250(variant)&&itemBases250[variant]===code)return variant;
 return undefined;
}
export function itemIcon250(code:string,variant?:string,enabled=false):string|undefined{
 const id=itemCode250(code,variant);
 return enabled&&id?"/assets/items250-private/"+id+".webp":undefined;
}
