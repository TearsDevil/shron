import type {BuffyActivity245} from "./buffy245Model";
export type BuffyStill246={file:string;size:number;ground:[number,number];scale:number;shadow:number};
// Closed 245A and Buffy-Marineris package measurement. All source frames
// preserve their own alpha, aspect ratio and original authored anatomy.
// Scale maps original pixels to the logical 540×960 room plane; body/contact
// sizes, not the box size or raised tail, determine apparent animal size.
export const buffyStills246={
 standing:{file:"cat-standing",size:512,ground:[256,472],scale:.17,shadow:33},
 grooming:{file:"cat-grooming",size:512,ground:[256,482],scale:.15,shadow:26},
 begging:{file:"cat-begging",size:512,ground:[255,476],scale:.13,shadow:20},
 sitting:{file:"pose-0",size:420,ground:[210,412],scale:.15,shadow:19},
 purring:{file:"pose-1",size:420,ground:[210,413],scale:.15,shadow:19},
 sleeping:{file:"pose-2",size:420,ground:[216,402],scale:.16,shadow:30},
 nav:{file:"cat-nav",size:512,ground:[256,473],scale:.17,shadow:33},
} as const satisfies Record<string,BuffyStill246>;
export type BuffyStillKey246=keyof typeof buffyStills246;
export const buffyPose246:Record<BuffyActivity245,Exclude<BuffyStillKey246,"nav">>={sleep:"sleeping",groom:"grooming",wander:"standing",purr:"purring",attention:"begging",watch:"sitting"};
// Communal actor always selects the actual shared server activity, *not*
// viewer-local relationship/quest flags or current hero status.
export function buffyStill246(activity:BuffyActivity245):BuffyStillKey246{return Object.hasOwn(buffyPose246,activity)?buffyPose246[activity]:"sitting";}
export function buffyStillSrc246(key:BuffyStillKey246){return `/assets/buffy246/${buffyStills246[key].file}.webp`;}
export const buffyActorBox246={logical:104,pixels:160,anchorX:80,anchorY:130};
export function buffyPoseLayout246(key:BuffyStillKey246){
 const pose=buffyStills246[key],ratio=buffyActorBox246.pixels/buffyActorBox246.logical;
 const s=pose.scale*ratio;
 return {x:buffyActorBox246.anchorX-pose.ground[0]*s,y:buffyActorBox246.anchorY-pose.ground[1]*s,size:pose.size*s,shadow:pose.shadow*ratio};
}
