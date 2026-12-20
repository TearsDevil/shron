// Expose only this theater's imports to the lazy boundary. Importing the
// package namespace kept unused Pixi classes exported in the first chunk.
export {Application,Assets,Container,Graphics,Sprite,Texture,Rectangle} from "pixi.js";
