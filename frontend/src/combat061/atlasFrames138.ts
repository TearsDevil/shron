import type {Texture as PixiTexture} from "pixi.js";

type Pixi=Pick<typeof import("pixi.js"),"Texture"|"Rectangle">;
// Same pixels and frame selection; create lightweight texture views only for
// visited frames. Repeated cells share one view inside this renderer.
export function atlasViews138(pixi:Pixi){
 const pages=new WeakMap<PixiTexture,Map<string,PixiTexture>>();
 return (base:PixiTexture,x:number,y:number,w:number,h:number)=>{
  let cells=pages.get(base);
  if(!cells){cells=new Map();pages.set(base,cells);}
  const key=x+":"+y+":"+w+":"+h;
  let view=cells.get(key);
  if(!view){view=new pixi.Texture({source:base.source,frame:new pixi.Rectangle(x,y,w,h)});cells.set(key,view);}
  return view;
 };
}
export async function atlasPages138(paths:string[],load:(url:string)=>Promise<PixiTexture|null>){
 const result:PixiTexture[]=[];
 for(const path of paths){
  const page=await load(path);
  if(!page)return null;
  result.push(page);
  if(result.length<paths.length)await new Promise<void>(resolve=>setTimeout(resolve,0));
 }
 return result;
}
