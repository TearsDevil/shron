type Link = {saveData?:boolean;effectiveType?:string};
type IdleScheduler = Pick<Window,"setTimeout"|"clearTimeout"> &
  Partial<Pick<Window,"requestIdleCallback"|"cancelIdleCallback">>;

export const loadBattleRenderer = () => import("./battlePixi");
const loadCanvas138 = () => import("./battleCanvas138");
const THRESHOLD_MS = 120;
const navigationDelay = ():number|undefined => {
 const timing = globalThis.performance?.getEntriesByType("navigation")[0] as PerformanceNavigationTiming|undefined;
 // HTML is no-store. Only same-origin navigation with a real transfer is evidence.
 if(timing && timing.transferSize>0 && timing.requestStart>0 && timing.responseEnd>=timing.fetchStart){
  // Include delivery of the small HTML, including engines that account for
  // network delay after the first response byte. No app-resource loading.
  return timing.responseEnd-timing.fetchStart;
 }
};
const effectiveType = (link:Link|undefined,observedMs:number|undefined) =>
 link?.effectiveType || (observedMs!==undefined ? observedMs<THRESHOLD_MS?"4g":"3g" : undefined);
export function battleRendererWarmPolicy(
 link:Link|undefined=(navigator as Navigator&{connection?:Link}).connection,
 observedMs:number|undefined=navigationDelay(),
):"prepare"|"confirmed"|"none" {
 const type=effectiveType(link,observedMs);
 if(link?.saveData||/^(slow-)?2g$/.test(type??""))return "none";
 return type==="3g"?"confirmed":"prepare";
}

// Downloads only the lazy renderer, not textures or unpublished hero art.
// Do not construct a Pixi Application until the actual battle view mounts.
export function prewarmBattleRenderer(
  link:Link|undefined=(navigator as Navigator&{connection?:Link}).connection,
  scheduler:IdleScheduler=window,
  visible:()=>boolean=()=>!document.hidden,
  load:()=>Promise<unknown>=loadBattleRenderer,
  loadFast:()=>Promise<unknown>=loadCanvas138,
  observedMs:number|undefined=navigationDelay(),
):()=>void {
  if(link?.saveData||/^(slow-)?2g$/.test(link?.effectiveType??"")||!visible())return ()=>{};
  let cancelled=false;
  const start=()=>{
    if(cancelled||!visible())return;
    void load().catch(()=>{});
    if(effectiveType(link,observedMs)==="4g")void loadFast().catch(()=>{});
  };
  if(typeof scheduler.requestIdleCallback==="function"){
    const id=scheduler.requestIdleCallback(start,{timeout:400});
    return ()=>{cancelled=true;scheduler.cancelIdleCallback?.(id);};
  }
  const id=scheduler.setTimeout(start,120);
  return ()=>{cancelled=true;scheduler.clearTimeout(id);};
}
