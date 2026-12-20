import {Container,Graphics} from "pixi.js";

export type VisualWeather130={
 part:"dawn"|"day"|"dusk"|"night";
 weather:"clear"|"rain"|"fog"|"wind"|"storm";
};
const daylight={
 dawn:{tint:0xf9b899,veil:.043,light:1,shade:.66},
 day:{tint:0xffe6a8,veil:.008,light:0,shade:.76},
 dusk:{tint:0xe9a07c,veil:.058,light:.78,shade:1.04},
 night:{tint:0x253961,veil:.12,light:0,shade:1.19},
} as const;

/** One child of the existing map stage; no canvas, assets, filters or ticker. */
export function makeMapWeather130(w:number,h:number){
 const layer=new Container();
 const wash=new Graphics().rect(0,0,w,h).fill(0xffffff);
 const glow=new Graphics();
 for(let i=0;i<4;i++)glow.ellipse(w*.35,h*.32,w*(.48-i*.067),h*(.39-i*.054)).fill({color:0xffdcb2,alpha:.017});
 // A pale branch stays in the sky, rather than flashing the full map or its controls.
 const bolt=new Graphics().moveTo(w*.81,h*.025).lineTo(w*.765,h*.080).lineTo(w*.793,h*.075)
  .lineTo(w*.746,h*.143).stroke({color:0xe0e8ff,width:2})
  .moveTo(w*.765,h*.080).lineTo(w*.734,h*.094).lineTo(w*.712,h*.133).stroke({color:0xc2d0ec,width:1.1});
 const droplets=new Container(), streaks=new Container();
 // The common clear opening creates no particle graphics.
 let rain:Graphics[]|undefined,wind:Graphics[]|undefined;
 function makeRain(){
  rain=Array.from({length:24},(_,i)=>new Graphics().moveTo(0,0).lineTo(-7-i%3,22+i%7)
   .stroke({color:0xc4e4e6,width:1.25,alpha:.34}));
  droplets.addChild(...rain);
  return rain;
 }
 function makeWind(){
  wind=Array.from({length:12},(_,i)=>new Graphics().moveTo(0,0).quadraticCurveTo(13,-6,26+i%7,-4)
   .stroke({color:0xd9e6d3,width:1.3,alpha:.3}));
  streaks.addChild(...wind);
  return wind;
 }
 layer.addChild(wash,glow,droplets,streaks,bolt);
 return {layer, draw(conditions:VisualWeather130|undefined, time:number, still:boolean, limited:boolean){
  layer.visible=!!conditions;
  if(!conditions)return 1;
  const {part,weather}=conditions;
  const light=daylight[part];
  wash.tint=light.tint;wash.alpha=light.veil;
  glow.visible=light.light>0;glow.alpha=light.light;
  const raining=weather==="rain"||weather==="storm";
  droplets.visible=raining;streaks.visible=weather==="wind";
  if(raining)(rain??makeRain()).forEach((g,i)=>{
   g.visible=i<(limited||still?8:weather==="storm"?24:18);
   if(g.visible){
    const t=still?0:time;
    g.position.set((i*73+w*3-(t*(weather==="storm"?106:70))%w)%w,
     (i*191+t*(weather==="storm"?264:192))%(h+36)-18);
   }
  });
  if(streaks.visible)(wind??makeWind()).forEach((g,i)=>{
   g.visible=i<(limited||still?4:12);
   if(g.visible)g.position.set(((i*97+(still?0:time*142))%(w+50))-30,(i*133+77)%h);
  });
  // At most one short, low-alpha, local pulse per 21 seconds; none in lightweight/reduced mode.
  const strike=time%21;
  bolt.visible=weather==="storm"&&!still&&!limited&&strike>=16&&strike<16.38;
  if(bolt.visible)bolt.alpha=.27*Math.sin((strike-16)/.38*Math.PI);
  return light.shade;
 }};
}
