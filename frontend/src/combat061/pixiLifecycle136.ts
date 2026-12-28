import {isForeground136,subscribeForeground136} from "../lifecycle/foreground136.ts";

type Clock={autoStart:boolean;started:boolean;count:number;start():void;stop():void};
type Shared={system:Clock;shared:Clock};
const owners=new WeakMap<Shared,{refs:number;dispose:()=>void}>();

// Pixi's renderer scheduler and interaction plugins use a global ticker, not
// Application.ticker. This game owns the Pixi clocks in its WebView.
export function acquirePixiLifecycle136(clocks:Shared){
  let lease=owners.get(clocks);
  if(!lease){
    const saved=[...new Set([clocks.system,clocks.shared])].map(clock=>({
      clock,autoStart:clock.autoStart,explicitlyStarted:clock.started&&!clock.autoStart,
    }));
    const update=(active=isForeground136(),restore=false)=>{
      for(const {clock,autoStart,explicitlyStarted} of saved){
        clock.autoStart=(active||restore)&&autoStart;
        if(!active)clock.stop();
        else if(clock.count>0&&(autoStart||explicitlyStarted))clock.start();
      }
    };
    const unsubscribe=subscribeForeground136(()=>update());
    update();
    lease={refs:0,dispose:()=>{
      // A scene may release ownership before its deferred renderer teardown.
      // Restore the global default policy but do not restart the pending
      // clock just because the last lease ended while Telegram is hidden.
      const active=isForeground136();unsubscribe();update(active,true);
    }};
    owners.set(clocks,lease);
  }
  lease.refs++;
  let released=false;
  return ()=>{
    if(released)return;
    released=true;
    if(!--lease.refs){owners.delete(clocks);lease.dispose();}
  };
}
