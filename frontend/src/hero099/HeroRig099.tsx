import {useEffect,useMemo,useState} from "react";
import {anchors099,layerTransform099,resolveRig099,type Look099,type Pose099,type RigAsset099} from "./rig099";

/** Empty until exact-preset master and overlays receive separate art approval.
 * Private calibration uploads never enter this registry. */
export const approvedRigs099:readonly RigAsset099[]=[];
export function hasApprovedHero099(look:Look099,pose:Pose099){
 return approvedRigs099.some(a=>!!resolveRig099(a,look,pose));
}
export function ApprovedHero099({look,pose,className,onReady}:{look:Look099;pose:Pose099;className?:string;onReady?:(ready:boolean)=>void}){
 const asset=approvedRigs099.find(a=>!!resolveRig099(a,look,pose));
 if(!asset)return null;
 return <HeroRig099 asset={asset} look={look} pose={pose} className={className} onReady={onReady} label="Модульный облик героя"/>;
}
export function HeroRig099({asset,look,pose,className,onReady,label,guides=false,immediate=false}:{
 asset:RigAsset099;look:Look099;pose:Pose099;label:string;className?:string;guides?:boolean;onReady?:(ready:boolean)=>void;immediate?:boolean;
}){
 const loadkey=JSON.stringify(look.loadout??{});
 const selected=useMemo(()=>resolveRig099(asset,look,pose),[asset,look.preset,look.gender,loadkey,pose]);
 const urls=selected?.layers.map(layer=>layer.url).join("\n")??"";
 const [decoded,setDecoded]=useState<string>();
 const [failed,fail]=useState<string>();
 const ready=!!selected&&(immediate||decoded===urls);
 useEffect(()=>{
  if(!urls||immediate)return;
  let live=true;
  const images=urls.split("\n").map(url=>{const im=new Image();im.src=url;return im;});
  void Promise.all(images.map(im=>im.decode())).then(()=>{if(live)setDecoded(urls)},()=>{if(live)fail(urls)});
  return()=>{live=false};
 },[urls,immediate]);
 useEffect(()=>{onReady?.(ready);return()=>onReady?.(false)},[ready,onReady]);
 if(!selected)return null;
 if(!ready)return <div className={className} hidden={!failed||failed!==urls} role={failed===urls?"status":undefined}>{failed===urls?"Изображение слоя недоступно":null}</div>;
 const [x,y]=selected.anchors.ground;
 return <svg className={className} viewBox="0 0 384 592" role="img" aria-label={label} data-rig099={selected.pose}
  width={384} height={592} preserveAspectRatio="xMidYMax meet">
  <g transform={`translate(${192-x} ${576-y})`}>
   {selected.layers.map(item=><image key={item.role+":"+(item.code??"")} data-rig099-layer={item.role} data-item={item.code}
    href={item.url} width={item.size[0]} height={item.size[1]} transform={layerTransform099(item)} preserveAspectRatio="none"/>)}
   {guides&&<g className="hero099-guides" aria-hidden="true">
     <path d={`M24 ${y}H360 M${x} 30V582`} stroke="#b89960" strokeDasharray="9 7" opacity=".8"/>
     {anchors099.map((a,i)=>{const [cx,cy]=selected.anchors[a];return <g key={a} data-anchor={a}>
       <circle cx={cx} cy={cy} r="5" fill="#f3cf86" stroke="#432a17" strokeWidth="2"/>
       <text x={cx+(i%2===0?8:-8)} y={cy+(a==="ground"?-13:-8)} textAnchor={i%2===0?"start":"end"}>{a}</text>
      </g>})}
   </g>}
  </g>
 </svg>;
}
