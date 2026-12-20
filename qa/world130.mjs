import {makeMapWeather130} from "../frontend/src/ui/weather130.ts";
import test from "node:test";
import assert from "node:assert/strict";
import {worldParts,worldWeather,readConditions130,delayConditions130,canShowWeather130,residentWeather130} from "../frontend/src/world130/conditions.ts";

test("all four times and five weathers have a valid explicit server projection",()=>{
 for(const part of worldParts)for(const weather of worldWeather){
  const c={part,weather,refreshIn:80,slot:10};
  assert.deepEqual(readConditions130(c),c);
 }
 for(const v of [null,undefined,{part:"snow",weather:"rain",refreshIn:5},{part:"day",weather:"snow",refreshIn:5},
  {part:"day",weather:"rain",refreshIn:-1},{part:"day",weather:"fog",refreshIn:Infinity}]){
  assert.equal(readConditions130(v),undefined);
 }
});

test("refresh is bounded; stale offers vanish without rolling a new authored event",()=>{
 assert.equal(delayConditions130(0),1000);
 assert.equal(delayConditions130(40),40250);
 assert.equal(delayConditions130(7200),3_600_000);
 const offer={part:"dawn",weather:"rain",slot:100};
 assert.ok(canShowWeather130(offer,{...offer,refreshIn:60}));
 assert.ok(!canShowWeather130(offer,{...offer,part:"day",refreshIn:60}));
 assert.ok(!canShowWeather130(offer,{...offer,weather:"clear",refreshIn:60}));
 assert.ok(!canShowWeather130(offer,undefined));
 assert.ok(!canShowWeather130(offer,{...offer,slot:101,refreshIn:60}));
});

test("residents have an individual voice for four phases and all non-clear conditions",()=>{
 const voiced=new Set();
 for(const id of ["elder","savvana","velta"]){
  const remarks=[
   ...worldParts.map(part=>residentWeather130(id,{part,weather:"clear"})),
   ...worldWeather.filter(weather=>weather!=="clear").map(weather=>residentWeather130(id,{part:"day",weather})),
  ];
  assert.ok(remarks.every(x=>typeof x==="string"&&x.length>20&&x.length<140));
  remarks.forEach(r=>voiced.add(r));
 }
 assert.equal(voiced.size,24);
});

test("Pixi weather budgets, reduced-motion lightning guard and teardown",()=>{
 const fx=makeMapWeather130(756,1344);
 const [, ,rain,wind,bolt]=fx.layer.children;
 const draw=(weather,still=false,limited=false,time=16.19)=>fx.draw({part:"night",weather},time,still,limited);
 const visible=group=>group.visible?group.children.filter(x=>x.visible).length:0;
 draw("clear");
 assert.equal(rain.children.length+wind.children.length,0);
 draw("rain");
 assert.equal(visible(rain),18);
 draw("storm");
 assert.equal(visible(rain),24);
 assert.ok(bolt.visible&&bolt.alpha<=.27);
 draw("storm",true);
 assert.equal(visible(rain),8);
 assert.equal(bolt.visible,false);
 draw("storm",false,true);
 assert.equal(bolt.visible,false);
 draw("storm",false,false,10);
 assert.equal(bolt.visible,false);
 draw("wind",false,true);
 assert.equal(visible(rain),0);
 assert.equal(visible(wind),4);
 draw("wind");
 assert.equal(visible(wind),12);
 fx.layer.destroy({children:true});
 assert.equal(fx.layer.destroyed,true);
});
