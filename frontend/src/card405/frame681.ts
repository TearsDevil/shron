// Five exact maintained runtime WebP derivatives from the existing art397
// frame family (not the source atlas). Content rectangle normalized against
// 416×624 original; frame/image/values remain independent layers.
export const frameRole681={
 attack:'blades',weapon:'blades',defense:'iron',armor:'iron',dodge:'birch',
 counter:'iron',tactical:'rope',consumable:'wax_seals',
} as const;
export const frameApertures681={
 blades:{x:54,y:111,w:308,h:277},iron:{x:73,y:166,w:265,h:214},
 birch:{x:54,y:118,w:309,h:278},rope:{x:77,y:123,w:262,h:235},
 wax_seals:{x:74,y:133,w:266,h:220},
} as const;
export function frame681(category:string){
 const role=frameRole681[category as keyof typeof frameRole681];if(!role)return;
 return {url:import.meta.env.BASE_URL+'assets/card681-frames/'+role+'.webp',aperture:frameApertures681[role],role};
}
