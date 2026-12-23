/** A voice scene replaces, rather than covers, its originating dialogue or
 * panel. It remains mounted while suspended, so the prior NPC conversation,
 * scroll position and selected details survive closing/reopening. Native
 * dialogs must be removed from the top layer; opacity alone leaves their
 * dark backdrops and focus traps active. Never hide the game viewport. */
export function suspendDialogueParent179(opener:HTMLElement|null){
 const native=opener?.closest<HTMLDialogElement>("dialog[open]");
 const panel=native??opener?.closest<HTMLElement>(".modal-backdrop,.story-panel,.mire-preparing,.mire-book,.ridge-body,[data-voice-parent]");
 if(!panel?.isConnected)return ()=>{};
 const previous=panel.getAttribute("data-voice-suspended");
 const wasInert=panel.inert;
 const wasOpen=!!native?.open;
 panel.setAttribute("data-voice-suspended","true");
 panel.inert=true;
 if(wasOpen)native!.close();
 let restored=false;
 return ()=>{
  if(restored)return;
  restored=true;
  if(!panel.isConnected)return;
  if(previous===null)panel.removeAttribute("data-voice-suspended");
  else panel.setAttribute("data-voice-suspended",previous);
  panel.inert=wasInert;
  if(wasOpen&&native!.isConnected&&opener?.isConnected&&!native!.open)native!.showModal();
 };
}
