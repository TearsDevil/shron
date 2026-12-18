type Link = {saveData?:boolean;effectiveType?:string};
type IdleScheduler = Pick<Window,"setTimeout"|"clearTimeout"> &
  Partial<Pick<Window,"requestIdleCallback"|"cancelIdleCallback">>;

export const loadBattleRenderer = () => import("./battlePixi");

// Downloads only the lazy renderer, not textures or unpublished hero art.
// Do not construct a Pixi Application until the actual battle view mounts.
export function prewarmBattleRenderer(
  link:Link|undefined=(navigator as Navigator&{connection?:Link}).connection,
  scheduler:IdleScheduler=window,
  visible:()=>boolean=()=>!document.hidden,
  load:()=>Promise<unknown>=loadBattleRenderer,
):()=>void {
  if(link?.saveData||/^(slow-)?2g$/.test(link?.effectiveType??"")||!visible())return ()=>{};
  let cancelled=false;
  const start=()=>{if(!cancelled&&visible())void load().catch(()=>{});};
  if(typeof scheduler.requestIdleCallback==="function"){
    const id=scheduler.requestIdleCallback(start,{timeout:400});
    return ()=>{cancelled=true;scheduler.cancelIdleCallback?.(id);};
  }
  const id=scheduler.setTimeout(start,120);
  return ()=>{cancelled=true;scheduler.clearTimeout(id);};
}
