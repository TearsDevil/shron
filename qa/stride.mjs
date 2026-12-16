import assert from "node:assert/strict";
import {leg} from "../frontend/src/game/stride.mjs";
for(let angle=0;angle<8;angle++){
  const horizontal=Math.abs(Math.cos(Math.PI*angle/4));
  for(let k=0;k<880;k++){
    const d=k/10;
    const feet=[-1,1].map(side=>leg(d,side,horizontal));
    assert.equal(feet.filter(f=>f.y===145).length>=1,true);
    for(const [i,f] of feet.entries()){
      assert.ok(f.ky>f.hip && f.ky<f.y && f.x>=-32 && f.x<=32 && f.y<=145);
      const next=leg(d+.1,i*2-1,horizontal);
      assert.ok(Math.hypot(f.x-next.x,f.y-next.y)<.4);
      if(!f.swing&&!next.swing)assert.ok(Math.abs(next.x-f.x+.1*horizontal)<1e-6);
    }
  }
}
console.log("7040 samples: planted sole, continuous swing, knee ordering, stance speed");
