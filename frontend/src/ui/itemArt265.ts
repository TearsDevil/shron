/** Six inspected, private preparation icons. Exact existing IDs only.
 * An icon does not enable its recipe nor alter the underlying resource.
 * Legacy "rope" and Marineris's unique salt gift are deliberately absent. */
export const prepIcons265=Object.freeze({
 splint261:"/assets/items265-private/splint261.webp",
 salve261:"/assets/items265-private/salve261.webp",
 rope261:"/assets/items265-private/rope261.webp",
 ritual_salt261:"/assets/items265-private/ritual_salt261.webp",
 smoke261:"/assets/items265-private/smoke261.webp",
 clean_water261:"/assets/items265-private/clean_water261.webp",
} as const);
export function prepIcon265(code:string,enabled=false):string|undefined{
 return enabled&&Object.hasOwn(prepIcons265,code)?prepIcons265[code as keyof typeof prepIcons265]:undefined;
}
