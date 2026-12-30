/** Closed art is visual only: never infer biography from rarity, quality,
 * level, XP, apparent wear, ownership, or a future option. */
export const cudgelIcons267=Object.freeze({
 base:"/assets/cudgel267-private/base.webp",
 bound:"/assets/cudgel267-private/bound.webp",
 donor:"/assets/cudgel267-private/donor.webp",
} as const);
export const traitIcons267=Object.freeze({
 voids:"/assets/cudgel267-private/voids.webp",
 true_swing:"/assets/cudgel267-private/true_swing.webp",
 long_service:"/assets/cudgel267-private/long_service.webp",
} as const);
export const interfaceIcons267=Object.freeze({
 memory:"/assets/cudgel267-private/memory.webp",
 wisdom:"/assets/cudgel267-private/wisdom.webp",
} as const);
function exact<T extends Readonly<Record<string,string>>>(mapping:T,key:string|undefined):string|undefined{
 return key&&Object.hasOwn(mapping,key)?mapping[key as keyof T]:undefined;
}
export function cudgelIcon267(code:string,appearance?:string,enabled=false):string|undefined{
 return enabled&&code==="knotted_cudgel"?exact(cudgelIcons267,appearance):undefined;
}
export function traitIcon267(earnedId?:string,enabled=false):string|undefined{
 return enabled?exact(traitIcons267,earnedId):undefined;
}
export function interfaceIcon267(id:string,enabled=false):string|undefined{
 return enabled?exact(interfaceIcons267,id):undefined;
}
