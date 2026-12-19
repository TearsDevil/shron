export const privateWorldArt=import.meta.env.VITE_WORLD078_PRIVATE_ART==="1";
export const worldArtRoot="/assets/world078-private/world_map_";
export const worldGroundUrl=worldArtRoot+"base.webp";
let cachedGround:HTMLImageElement|undefined;
export function warmWorldGround(priority:"low"|"high"="low"){
 if(!privateWorldArt)return;
 if(cachedGround){if(priority==="high")cachedGround.fetchPriority="high";return;}
 const img=new Image();
 cachedGround=img;
 img.fetchPriority=priority;
 img.decoding="async";
 img.src=worldGroundUrl;
 void img.decode().catch(()=>{if(cachedGround===img)cachedGround=undefined;});
}
