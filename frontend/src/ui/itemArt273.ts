/** Checked exact existing item only. This is not a new Tikhovodie resource.
 * The infusion's silhouette matches Знахарский настой. Required city items
 * remain reserved for correct illustrations, not forced name aliases. */
const TIKH_273_ICONS=Object.freeze({tonic:"/assets/tikhovodie273-private/items/tonic.webp"} as const);
export function itemIcon273(code:string,enabled=false):string|undefined {
 return enabled&&Object.hasOwn(TIKH_273_ICONS,code)?TIKH_273_ICONS[code as keyof typeof TIKH_273_ICONS]:undefined;
}
