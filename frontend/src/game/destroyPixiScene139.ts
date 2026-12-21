import type { Application } from "pixi.js";

// In Pixi 8, renderer.destroy(true) releases process-wide pools as well as
// the view. Map and combat have different lifetimes; neither owns the pools.
export function destroyPixiScene139(app: Pick<Application,"destroy">) {
  app.destroy(
    {removeView:true,releaseGlobalResources:false},
    {children:true,context:true},
  );
}
