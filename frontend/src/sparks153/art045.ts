// Optional original 092 production-resolution derivatives. With none bundled,
// keep using the existing published hearth sprite instead of issuing a 404.
const pack=import.meta.glob<string>("./art045/*.webp",{eager:true,query:"?url",import:"default"});
export const art045=(id:"spark-lit"|"spark-empty"|"navi-aura"|"rite-glow")=>pack[`./art045/${id}.webp`];
