import {parseRig099,type Point099,type Rig099} from "./rig099";

export type LocalRig099={rig:Rig099;urls:Readonly<Record<string,string>>};
export const limits099={pngs:80,manifest:128*1024,png:3*1024*1024,total:28*1024*1024,pixels:1024*1024,side:1024};
const signature=[137,80,78,71,13,10,26,10];
type Png099={width:number;height:number;bytes:Uint8Array};
function problem(file:string,details:string):never {throw new Error(file+" — "+details);}
export function readPng099(buffer:ArrayBuffer,file:string):Png099 {
 const bytes=new Uint8Array(buffer), view=new DataView(buffer);
 if(bytes.length<45||signature.some((value,i)=>bytes[i]!==value)||view.getUint32(8)!==13||view.getUint32(12)!==0x49484452)
  problem(file,"не найден корректный PNG/IHDR.");
 const width=view.getUint32(16),height=view.getUint32(20);
 if(!width||!height||width>limits099.side||height>limits099.side||width*height>limits099.pixels)
  problem(file,`размер ${width}×${height} вне пределов локального стенда.`);
 if(bytes[24]!==8||bytes[25]!==6||bytes[26]!==0||bytes[27]!==0||bytes[28]>1)
  problem(file,"безопасный формат — PNG RGBA, 8 бит на канал.");
 let end=false,idat=false;
 for(let pos=8;pos+12<=bytes.length;){
  const count=view.getUint32(pos), type=view.getUint32(pos+4);
  const next=pos+12+count;
  if(next>bytes.length)problem(file,"PNG обрывается внутри блока.");
  if(type===0x6163544c||type===0x6663544c||type===0x66644154)
   problem(file,"нужен один статический кадр PNG, не APNG.");
  if(type===0x49444154)idat=true;
  if(type===0x49454e44){end=count===0&&next===bytes.length;break;}
  pos=next;
 }
 if(!end||!idat)problem(file,"нет корректно завершённых данных PNG.");
 return {width,height,bytes};
}
type Alpha099={width:number;height:number;at:(x:number,y:number)=>number};
function pixels099(data:ImageData,file:string):Alpha099 {
 const {data:rgba,width,height}=data;
 let clear=0,visible=0;
 for(let i=3;i<rgba.length;i+=4){if(rgba[i]<=8)clear++;if(rgba[i]>=40)visible++;}
 if(visible<Math.min(24,Math.ceil(width*height*.08)))problem(file,"нет различимых непрозрачных пикселей.");
 if(clear<Math.min(24,Math.ceil(width*height*.015)))problem(file,"нет достаточной прозрачной области; проверь фон.");
 return {width,height,at:(x,y)=>rgba[(y*width+x)*4+3]};
}
async function decode099(file:File,w:number,h:number):Promise<Alpha099> {
 let bitmap:ImageBitmap|undefined;
 try{bitmap=await createImageBitmap(file);}catch{problem(file.name,"браузер не смог декодировать PNG.");}
 try{
  if(bitmap.width!==w||bitmap.height!==h)problem(file.name,`декодированный размер ${bitmap.width}×${bitmap.height}, ожидался ${w}×${h}.`);
  const canvas=document.createElement("canvas");
  canvas.width=w;canvas.height=h;
  const ctx=canvas.getContext("2d",{willReadFrequently:true});
  if(!ctx)problem(file.name,"не удалось прочитать пиксели на этом устройстве.");
  ctx.drawImage(bitmap,0,0);
  return pixels099(ctx.getImageData(0,0,w,h),file.name);
 }finally{bitmap.close();}
}
export function meetsAnchor099(im:Alpha099,point:Point099,radius:number) {
 const [x,y]=point;
 let count=0;
 for(let yy=Math.max(0,Math.floor(y-radius));yy<=Math.min(im.height-1,Math.ceil(y+radius));yy++){
  for(let xx=Math.max(0,Math.floor(x-radius));xx<=Math.min(im.width-1,Math.ceil(x+radius));xx++){
   if((xx-x)**2+(yy-y)**2<=radius**2&&im.at(xx,yy)>=64&&++count>=6)return true;
  }
 }
 return false;
}
type AnchorTest099={pose:string;label:string;point:Point099;radius:number};
const tested099=[["leftFoot","левая стопа",14],["rightFoot","правая стопа",14],["mainGrip","хват ведущей руки",12],["offGrip","хват второй руки",12]] as const;
export async function inspectLocal099(files:readonly File[],signal:AbortSignal):Promise<{rig:Rig099;images:ReadonlyMap<string,File>}> {
 const check=()=>signal.throwIfAborted();
 check();
 if(files.length<2||files.length>limits099.pngs+1)throw new Error("Выбери один JSON и от 1 до 80 PNG одним выбором.");
 if(files.reduce((sum,file)=>sum+file.size,0)>limits099.total)throw new Error("Пакет больше 28 МиБ.");
 const manifests=files.filter(file=>/\.json$/i.test(file.name));
 if(manifests.length!==1)throw new Error("Нужен ровно один файл манифеста JSON.");
 const [manifest]=manifests;
 if(manifest.size>limits099.manifest)problem(manifest.name,"манифест больше 128 КиБ.");
 const manifestText=await manifest.text();check();
 let data:unknown;
 try{data=JSON.parse(manifestText.replace(/^\uFEFF/,""));}catch{problem(manifest.name,"не удалось прочитать JSON.");}
 const rig=parseRig099(data),images=new Map<string,File>();
 for(const file of files) {
  if(file===manifest)continue;
  if(!/\.png$/i.test(file.name))problem(file.name,"поддерживаются только файлы .png.");
  if(file.size>limits099.png)problem(file.name,"PNG больше 3 МиБ.");
  if(images.has(file.name))problem(file.name,"это имя встречается больше одного раза.");
  images.set(file.name,file);
 }
 const expected=new Map<string,{size:Point099;anchors:AnchorTest099[]}>();
 for(const [pose,value] of Object.entries(rig.poses)) {
  if(!value)continue;
  for(const layer of value.layers){
   let entry=expected.get(layer.file);
   if(entry&&(entry.size[0]!==layer.size[0]||entry.size[1]!==layer.size[1]))
    problem(layer.file,"манифест указывает разные размеры одного файла.");
   if(!entry){entry={size:layer.size,anchors:[]};expected.set(layer.file,entry);}
   if(layer.role==="body")
    for(const [anchor,label,radius] of tested099)entry.anchors.push({pose,label,point:value.anchors[anchor],radius});
  }
 }
 for(const name of images.keys())if(!expected.has(name))problem(name,"этого файла нет в манифесте.");
 for(const [name,{size:[w,h],anchors}] of expected) {
  check();
  const file=images.get(name);if(!file)problem(name,"файл указан в манифесте, но не выбран.");
  const png=readPng099(await file.arrayBuffer(),name);
  if(png.width!==w||png.height!==h)problem(name,`фактический размер ${png.width}×${png.height}, в манифесте ${w}×${h}.`);
  check();
  const alpha=await decode099(file,w,h);
  check();
  for(const {point,radius,pose,label} of anchors)
   if(!meetsAnchor099(alpha,point,radius))problem(name,`${pose}: ${label} (${point[0]}, ${point[1]}) не совпадает с видимым телом в пределах ${radius} px.`);
 }
 return {rig,images};
}
