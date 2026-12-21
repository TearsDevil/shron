let pending:Promise<typeof import("./BagModal148")>|undefined;
export function loadBag148(){
 return pending??=(import("./BagModal148").catch(error=>{pending=undefined;throw error;}));
}
export function warmBag148(){
 void loadBag148().catch(()=>{});
}
