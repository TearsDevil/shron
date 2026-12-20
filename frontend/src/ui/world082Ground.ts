export const privateWorldArt=import.meta.env.VITE_WORLD078_PRIVATE_ART==="1";
export const worldArtRoot="/assets/world078-private/world_map_";
export const worldGroundUrl=worldArtRoot+"base.webp";
let warmStarted=false;
export function warmWorldGround(){
 if(!privateWorldArt||warmStarted)return;
 warmStarted=true;
 // Populate the browser HTTP cache without pinning a decoded landscape in JS.
 void fetch(worldGroundUrl,{priority:"low"}).then(async response=>{
  await response.arrayBuffer();
  if(!response.ok)warmStarted=false;
 }).catch(()=>{warmStarted=false;});
}
