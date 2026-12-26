import {test} from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {admitsClock223,advanceClock223,beginRequest223,currentRequest223,newestSparks223,
 projectionClock223,requestStamp223,resetGeneration223,stampResponse223,validVitals223,RECOVERY_REFRESH223} from "../../frontend/src/store/snapshot223.ts";

const stamp=(t=1000,r=12,n=1)=>({serverTime:t,revision:r,serial:n});
test("old GET/WS and old revision cannot replace newer command or recovery",()=>{
 const current=stamp(2000,15,9);
 for(const incoming of [stamp(1999,15,12),stamp(2100,14,15),stamp(2000,15,8)])
  assert.equal(admitsClock223(current,incoming),false);
 assert.equal(admitsClock223(current,stamp(2100,15,1)),true);
 assert.equal(admitsClock223(current,stamp(2100,16,10)),true);
 // Wall clock moved backward while a newer command actually committed.
 const afterCorrection=stamp(1900,16,20);
 assert.equal(admitsClock223(current,afterCorrection),true);
 assert.equal(admitsClock223(advanceClock223(current,afterCorrection),stamp(2100,15,21)),false);
});
test("response arrival order not used; same-time and old protocol use request generation",()=>{
 resetGeneration223();
 const a=beginRequest223("owner"),b=beginRequest223("owner",true);
 const first={serverTime:1200,revision:4},second={serverTime:1200,revision:4,snapshot:{}};
 stampResponse223(second,b);stampResponse223(first,a);
 assert.equal(requestStamp223(first),a);
 assert.equal(requestStamp223(second.snapshot),b);
 assert.equal(admitsClock223(projectionClock223(second,b),projectionClock223(first,a)),false);
 assert.equal(admitsClock223(projectionClock223({},b),projectionClock223({},a)),false);
 assert.equal(currentRequest223(b,"different-owner"),false);
 resetGeneration223();assert.equal(currentRequest223(b,"owner"),false);
 assert.equal(currentRequest223(beginRequest223("owner"),"owner"),true);
});
test("partial projections retain the highest known revision/time across legacy inputs",()=>{
 const a=stamp(1200,5,9),b={serial:12};
 assert.deepEqual(advanceClock223(a,b),stamp(1200,5,12));
 assert.equal(admitsClock223(advanceClock223(a,b),stamp(1100,5,13)),false);
});
test("40 synthetic transition responses, duplicate/reversed arrival keeps newest numbers",()=>{
 let clock,values;
 for(let i=0;i<40;i++){
  const next=stamp(1000+i*100,10+i,i+1);
  if(admitsClock223(clock,next)){clock=advanceClock223(clock,next);values={hp:75+i%25,energy:53+i%20,quantity:i+2,durability:50-i};}
  // delayed inventory and HUD response from previous route/reconnect.
  assert.equal(admitsClock223(clock,stamp(900+i*100,9+i,i)),false);
  assert.deepEqual(values,{hp:75+i%25,energy:53+i%20,quantity:i+2,durability:50-i});
 }
 assert.equal(clock.revision,49);
});
test("Sparks never regress to an older command/clock",()=>{
 const newer={commandRev:4,now:80,sparks:3};
 assert.equal(newestSparks223(newer,{commandRev:3,now:90,sparks:5}),newer);
 assert.equal(newestSparks223(newer,{commandRev:4,now:79,sparks:5}),newer);
 assert.equal(newestSparks223(newer,{commandRev:5,now:90,sparks:2}).sparks,2);
});
test("vitals use exact server integers and cadence is bounded",()=>{
 const read={hp:75,max_hp:100,stamina:53,max_stamina:105};
 assert.equal(validVitals223(read),true);
 assert.equal(validVitals223({...read,hp:101}),false);
 assert.equal(validVitals223({...read,stamina:NaN}),false);
 assert.equal(validVitals223(undefined),false);
 assert.equal(RECOVERY_REFRESH223,15000);
 const bed=readFileSync(new URL("../../frontend/src/ui/BedRestModal.tsx",import.meta.url),"utf8");
 assert.ok(!bed.includes("onCollect();"));
 assert.match(bed,/onClick=\{onCollect\}/);
 const mobile=readFileSync(new URL("../../frontend/src/ui/MobileShell030.tsx",import.meta.url),"utf8");
 assert.match(mobile,/publishVitals223\(s\)/);
 assert.match(mobile,/RECOVERY_REFRESH223/);
 assert.match(mobile,/navigator\.onLine&&!gate\.current/);
});
