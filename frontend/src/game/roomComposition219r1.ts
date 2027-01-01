/** Closed visual staging only. Each mapping is reversible on the authored
 * 540x960 logical plane. No waypoint, item, save or server rule is changed.
 * Landmarks are measured on the accepted 217 paintings. */
export type RoomPoint=[number,number];
type Camera={xs:readonly RoomPoint[];base:number;logical:number;slope:number;shear:number;center:number};
const linear=(points:readonly RoomPoint[],value:number,reverse=false)=>{
 const ax=reverse?1:0,ay=reverse?0:1,ordered=reverse&&points[0][1]>points.at(-1)![1]?[...points].reverse():points;
 let i=0;while(i<ordered.length-2&&value>ordered[i+1][ax])i++;
 const a=ordered[i],b=ordered[i+1];return a[ay]+(value-a[ax])*(b[ay]-a[ay])/(b[ax]-a[ax]);
};
const cameras:Record<string,Camera>={
 // 0.9.7 workshop: same native logical plane, only 160 logical ceiling units cropped from presentation.
 storage_648:{xs:[[0,0],[540,540]],base:0,logical:160,slope:1.2,shear:0,center:270},
 izba:{xs:[[0,0],[540,540]],base:560,logical:615,slope:1.04,shear:0,center:270},
 cellar_1:{xs:[[0,0],[120,111],[243,166],[309,304],[380,445],[540,540]],base:565,logical:735,slope:1.40,shear:-.35,center:260},
 butchery_2:{xs:[[0,520],[540,0]],base:570,logical:620,slope:.98,shear:0,center:270},
 smeltery_3:{xs:[[0,10],[120,150],[270,310],[365,445],[540,540]],base:550,logical:625,slope:1.02,shear:.23,center:365},
 herbalist_4:{xs:[[0,0],[200,180],[330,440],[540,540]],base:550,logical:630,slope:1.12,shear:0,center:270},
 sanctum_5:{xs:[[0,0],[150,70],[329,245],[401,300],[540,540]],base:570,logical:643,slope:.95,shear:0,center:270},
};
const stagger=(room:string|undefined,y:number)=>room==="butchery_2"?-60*Math.max(0,1-Math.abs(y-770)/90):0;
export function stagePoint219r1(room:string|undefined,p:RoomPoint):RoomPoint{
 const c=room&&cameras[room];if(!c)return p;
 return [linear(c.xs,p[0])+stagger(room,p[1]),c.base+(p[1]-c.logical)*c.slope+(p[0]-c.center)*c.shear];
}
export function logicalPoint219r1(room:string|undefined,p:RoomPoint):RoomPoint{
 const c=room&&cameras[room];if(!c)return p;const initialY=c.logical+(p[1]-c.base)/c.slope;
 const x=linear(c.xs,p[0]-stagger(room,initialY),true);
 return [x,c.logical+(p[1]-c.base-(x-c.center)*c.shear)/c.slope];
}
type PropDesign={point?:RoomPoint;size?:RoomPoint;portal?:boolean;label?:RoomPoint;depth?:number;surface?:boolean};
const designs:Record<string,PropDesign>={
 // Physical stair connects to the rear wall, rather than a detached ladder.
 stairs:{size:[200,174],label:[195,595]},
 workbench:{size:[154,120],label:[112,701]},
 rune_door172:{point:[456,505],size:[145,66],label:[455,520],portal:true},
 // F2: the painted left entrance IS the stairs from the previous floor.
 up2:{point:[53,555],size:[92,74],label:[63,566],portal:true},
 ledger172:{point:[200,525],size:[38,38],label:[200,578],surface:true,depth:563},
 drying172:{size:[122,118],label:[432,638]},
 vat172:{size:[116,102],label:[79,713]},
 table172:{size:[108,127],label:[264,735]},
 chest172:{size:[90,78],label:[416,811]},
 lower_hatch174:{size:[111,102],label:[145,834]},
 // F3: massive fixed forge below the hood; tools beside it; cool right wall.
 up3:{point:[464,541],size:[108,77],label:[449,555],portal:true},
 forge174:{size:[190,196],label:[147,668]},
 grind174:{point:[445,640],size:[88,91],label:[371,655]},
 anvil174:{point:[486,730],size:[76,98],label:[485,747]},
 chest174:{size:[95,82],label:[129,768]},
 lower_hatch176:{size:[108,72],label:[460,826]},
 // F4: herb rack against wall, kettle in front at separate depth, preparation
 // table under the right light. Ledger is actually supported by tabletop.
 up4:{point:[484,558],size:[88,70],label:[450,571],portal:true},
 shelf:{size:[107,146],label:[206,643]},
 healer:{size:[112,107],label:[451,745]},
 ledger:{point:[454,668],size:[42,40],label:[417,670],surface:true,depth:728},
 cauldron:{point:[129,762],size:[110,127],label:[213,767]},
 chest176:{point:[488,811],size:[88,76],label:[466,817]},
 lower_hatch194:{point:[58,822],size:[76,72],label:[100,823]},
 // F5: altar belongs on the axis of the seal, never against the right wall.
 altar194:{size:[163,112],label:[300,658]},
 up5:{point:[43,518],size:[78,90],label:[48,536],portal:true},
 bed:{point:[111,870],size:[285,214],depth:864},chest:{size:[110,96]},hatch_stand:{size:[152,96]},woodpile:{size:[70,50]},south_east:{size:[96,62]},
};
export function propDesign219r1(room:string,id:string,p:RoomPoint,size:RoomPoint):{point:RoomPoint;size:RoomPoint;portal:boolean;label:RoomPoint;depth:number;surface:boolean}{
 const d=designs[id]??{};const point=d.point??stagePoint219r1(room,p);
 return {point,size:d.size??size,portal:!!d.portal,label:d.label??[point[0],point[1]+13],depth:d.depth??Math.round(point[1]),surface:!!d.surface};
}
/** Decorative pieces are only physically motivated adjuncts to existing
 * stations; no standalone decoration in the traversal lane. */
export function details219r1(room:string):readonly {name:string;point:RoomPoint;size:RoomPoint;depth:number}[]{
 if(room==="smeltery_3")return [{name:"coal_sack",point:[58,621],size:[55,58],depth:621}];
 if(room==="butchery_2")return [{name:"barrel",point:[200,558],size:[52,60],depth:558}];
 return [];
}
