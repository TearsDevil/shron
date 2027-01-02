// SHR-708: art-only exact ambient enemy projection, never a gameplay registry.
// Caller must provide the authoritative native ambient road view. No fuzzy,
// case-insensitive, prototype or enemyKind fallback. Unknown stays unknown.
export type AmbientPose708 = "idle" | "warning" | "attack" | "defeated";
type Vec708 = readonly [number,number];
type Bounds708 = readonly [number,number,number,number];
export type AmbientPoseGeometry708 = Readonly<{bounds:Bounds708;ground:Vec708}>;
export type AmbientDescriptor708 = Readonly<{
 id:string;axis:512;fitBoundsRelativeToGround:Bounds708;
 poses:Readonly<Record<AmbientPose708,AmbientPoseGeometry708>>;
}>;
export type AmbientFrame708 = AmbientPoseGeometry708 & Readonly<{id:string;pose:AmbientPose708;axis:512;url:string;fitBoundsRelativeToGround:Bounds708}>;
const descriptors:Readonly<Record<string,AmbientDescriptor708>> = Object.freeze({
 "Лесные упыри-следопыты":{"id":"forest_ghoul","axis":512,"fitBoundsRelativeToGround":[-266,-436,233,0],"poses":{"idle":{"bounds":[39,60,415,485],"ground":[280,485]},"warning":{"bounds":[29,43,439,479],"ground":[277,479]},"attack":{"bounds":[26,76,490,464],"ground":[292,464]},"defeated":{"bounds":[20,292,486,487],"ground":[253,487]}}},
 "Погостные упыри":{"id":"graveyard_ghoul","axis":512,"fitBoundsRelativeToGround":[-253,-463,223,0],"poses":{"idle":{"bounds":[141,115,415,487],"ground":[276,487]},"warning":{"bounds":[103,24,395,487],"ground":[275,487]},"attack":{"bounds":[28,115,472,461],"ground":[281,461]},"defeated":{"bounds":[32,313,483,491],"ground":[260,491]}}},
 "Одичавшие псы":{"id":"feral_dog","axis":512,"fitBoundsRelativeToGround":[-257,-370,231,0],"poses":{"idle":{"bounds":[51,92,484,462],"ground":[293,462]},"warning":{"bounds":[35,140,478,460],"ground":[282,460]},"attack":{"bounds":[31,94,505,396],"ground":[288,462]},"defeated":{"bounds":[27,263,488,436],"ground":[257,436]}}},
 "Каменный сторож":{"id":"stone_guardian","axis":512,"fitBoundsRelativeToGround":[-235,-450,235,0],"poses":{"idle":{"bounds":[76,88,445,479],"ground":[257,479]},"warning":{"bounds":[39,27,466,477],"ground":[271,477]},"attack":{"bounds":[24,101,494,474],"ground":[259,474]},"defeated":{"bounds":[25,196,478,478],"ground":[253,478]}}},
 "Водяные упыри":{"id":"water_ghoul","axis":512,"fitBoundsRelativeToGround":[-248,-449,236,0],"poses":{"idle":{"bounds":[58,82,434,488],"ground":[284,488]},"warning":{"bounds":[66,34,463,483],"ground":[264,483]},"attack":{"bounds":[26,83,475,470],"ground":[274,470]},"defeated":{"bounds":[18,283,486,491],"ground":[250,491]}}},
 "Осквернённые стражи":{"id":"defiled_guard","axis":512,"fitBoundsRelativeToGround":[-251,-465,226,0],"poses":{"idle":{"bounds":[118,52,410,493],"ground":[306,493]},"warning":{"bounds":[70,23,435,488],"ground":[270,488]},"attack":{"bounds":[39,88,481,474],"ground":[290,474]},"defeated":{"bounds":[27,249,487,490],"ground":[261,490]}}},
 "Порождение разлома":{"id":"rift_creature","axis":512,"fitBoundsRelativeToGround":[-251,-454,232,0],"poses":{"idle":{"bounds":[97,73,436,490],"ground":[290,490]},"warning":{"bounds":[27,37,479,491],"ground":[273,491]},"attack":{"bounds":[22,67,483,484],"ground":[273,484]},"defeated":{"bounds":[21,226,483,485],"ground":[251,485]}}},
 "Тени под затворами":{"id":"sluice_shadow","axis":512,"fitBoundsRelativeToGround":[-249,-455,234,0],"poses":{"idle":{"bounds":[126,42,447,495],"ground":[262,495]},"warning":{"bounds":[51,41,414,496],"ground":[249,496]},"attack":{"bounds":[24,66,507,475],"ground":[273,475]},"defeated":{"bounds":[37,216,484,484],"ground":[271,484]}}}
});
export function ambientArt708(enemyName:unknown,native:boolean):AmbientDescriptor708|undefined{
 if(native!==true||typeof enemyName!=="string"||!Object.hasOwn(descriptors,enemyName))return undefined;
 return descriptors[enemyName];
}
// Explicit pose only. Never infer victory from inactive, retreat from hp,
// heavy intent from kind, or attack from a speculative local animation.
const urls708:Readonly<Record<string,string>>=Object.freeze({"forest_ghoul-idle":"/assets/enemy704/forest_ghoul-idle.webp","forest_ghoul-warning":"/assets/enemy704/forest_ghoul-warning.webp","forest_ghoul-attack":"/assets/enemy704/forest_ghoul-attack.webp","forest_ghoul-defeated":"/assets/enemy704/forest_ghoul-defeated.webp","graveyard_ghoul-idle":"/assets/enemy704/graveyard_ghoul-idle.webp","graveyard_ghoul-warning":"/assets/enemy704/graveyard_ghoul-warning.webp","graveyard_ghoul-attack":"/assets/enemy704/graveyard_ghoul-attack.webp","graveyard_ghoul-defeated":"/assets/enemy704/graveyard_ghoul-defeated.webp","feral_dog-idle":"/assets/enemy704/feral_dog-idle.webp","feral_dog-warning":"/assets/enemy704/feral_dog-warning.webp","feral_dog-attack":"/assets/enemy704/feral_dog-attack.webp","feral_dog-defeated":"/assets/enemy704/feral_dog-defeated.webp","stone_guardian-idle":"/assets/enemy704/stone_guardian-idle.webp","stone_guardian-warning":"/assets/enemy704/stone_guardian-warning.webp","stone_guardian-attack":"/assets/enemy704/stone_guardian-attack.webp","stone_guardian-defeated":"/assets/enemy704/stone_guardian-defeated.webp","water_ghoul-idle":"/assets/enemy704/water_ghoul-idle.webp","water_ghoul-warning":"/assets/enemy704/water_ghoul-warning.webp","water_ghoul-attack":"/assets/enemy704/water_ghoul-attack.webp","water_ghoul-defeated":"/assets/enemy704/water_ghoul-defeated.webp","defiled_guard-idle":"/assets/enemy704/defiled_guard-idle.webp","defiled_guard-warning":"/assets/enemy704/defiled_guard-warning.webp","defiled_guard-attack":"/assets/enemy704/defiled_guard-attack.webp","defiled_guard-defeated":"/assets/enemy704/defiled_guard-defeated.webp","rift_creature-idle":"/assets/enemy704/rift_creature-idle.webp","rift_creature-warning":"/assets/enemy704/rift_creature-warning.webp","rift_creature-attack":"/assets/enemy704/rift_creature-attack.webp","rift_creature-defeated":"/assets/enemy704/rift_creature-defeated.webp","sluice_shadow-idle":"/assets/enemy704/sluice_shadow-idle.webp","sluice_shadow-warning":"/assets/enemy704/sluice_shadow-warning.webp","sluice_shadow-attack":"/assets/enemy704/sluice_shadow-attack.webp","sluice_shadow-defeated":"/assets/enemy704/sluice_shadow-defeated.webp"});
export function ambientFrame708(enemyName:unknown,native:boolean,pose:AmbientPose708):AmbientFrame708|undefined{
 const d=ambientArt708(enemyName,native);
 if(!d||!Object.hasOwn(d.poses,pose))return undefined;
 const geometry=d.poses[pose];
 return {...geometry,id:d.id,pose,axis:d.axis,url:urls708[d.id+"-"+pose],fitBoundsRelativeToGround:d.fitBoundsRelativeToGround};
}
type ArenaStyle708=Readonly<{width:number;height:number;left:number;top:number}>;
// Fixed envelope fit prevents defeated/attack/warning zoom or silhouette jumps.
// Pixel anchor is chosen by the caller to match an actual scene ground line.
// Fit the largest pose extents, then all four reachable poses use SAME scale.
// Clip art itself only outside transparent padding; visible sprite stays in arena.
export function ambientFit708(
 frame:AmbientFrame708,arenaWidth:number,arenaHeight:number,
 groundX=arenaWidth*.68,groundY=arenaHeight*.90,
 heightFraction=.56,widthFraction=.62,
):ArenaStyle708|undefined{
 if(![arenaWidth,arenaHeight,groundX,groundY,heightFraction,widthFraction].every(Number.isFinite)||arenaWidth<=0||arenaHeight<=0||groundX<=0||groundX>=arenaWidth||groundY<=0||groundY>=arenaHeight||heightFraction<=0||widthFraction<=0)return undefined;
 const [x0,y0,x1,y1]=frame.fitBoundsRelativeToGround;
 if(!(x0<x1&&y0<y1))return undefined;
 const margins=[
   arenaWidth*Math.min(1,widthFraction)/(x1-x0),
   arenaHeight*Math.min(1,heightFraction)/(y1-y0),
   x0<0?groundX/(-x0):Infinity,
   x1>0?(arenaWidth-groundX)/x1:Infinity,
   y0<0?groundY/(-y0):Infinity,
   y1>0?(arenaHeight-groundY)/y1:Infinity,
 ];
 const scale=Math.min(...margins);
 if(!Number.isFinite(scale)||scale<=0)return undefined;
 return {width:frame.axis*scale,height:frame.axis*scale,left:groundX-frame.ground[0]*scale,top:groundY-frame.ground[1]*scale};
}
