import {contentAsset147,warmAsset147} from "../art/contentAssets147.ts";

export const privateWorldArt=import.meta.env.VITE_WORLD078_PRIVATE_ART==="1";
export const worldArtRoot="/assets/world078-private/world_map_";
export const worldGroundUrl=contentAsset147(worldArtRoot+"base.webp");

// The only speculative graphic is the next map backdrop. Disable this
// on slow / save-data connections, during transitions and in the background.
export function warmWorldGround(){
 if(privateWorldArt)return warmAsset147(worldGroundUrl);
}
