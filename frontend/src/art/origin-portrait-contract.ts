// Render-only keys: do not use these values as appearance, profession or save IDs.
export const originPortraitIds = ["hunter","craftsman","wanderer","herbalist","rogue_guardsman","fisherman"] as const;
type Origin = typeof originPortraitIds[number];
type Sex = "M" | "F";

export function approvedOriginPortrait(
    origin: string | undefined, sex: string, approved: readonly string[], builtFiles: Readonly<Record<string,string>>,
): string | undefined {
    if (!originPortraitIds.some(id=>id===origin) || (sex!=="M" && sex!=="F"))return;
    const key=`${origin as Origin}-${sex as Sex}`;
    if (!approved.includes(key))return;
    // Paths are generated from canonical IDs, not accepted from the API or the catalog.
    return builtFiles[`./origin-portraits/${key}.webp`];
}
