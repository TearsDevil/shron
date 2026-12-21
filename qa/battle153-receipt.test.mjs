import {test} from "node:test";
import assert from "node:assert/strict";
import {createRequire} from "node:module";
import {fileURLToPath} from "node:url";
import {opponent153,positiveAmount153,receiptLife153} from "../frontend/src/sparks153/battleReceipt.ts";

const life={id:"hunt.1",severity:"death",lost_spark:true,cause:"Решающий удар Мавки",place:"Гнилая Топь",enemyId:"mavka",time:50,
 epigraph:"Сними венок с чужой могилы",loot:[{code:"dry_branch",name:"Сухой сук",quantity:2}],worn:[{code:"hide_coat",conditionLost:3}]};

test("a known opponent gets a title, an unknown id never does",()=>{
 assert.equal(opponent153("mavka"),"Мавка");assert.equal(opponent153("mavka"," Ночная Мавка "),"Ночная Мавка");
 assert.equal(opponent153("toString"),undefined);
 assert.ok(positiveAmount153(1));assert.equal(positiveAmount153(undefined),false);assert.equal(positiveAmount153(NaN),false);
});
test("no old fatal result on retreat, victory, or defeat by a different opponent",()=>{
 assert.equal(receiptLife153({kind:"retreat",enemyId:"mavka"},life),undefined);
 assert.equal(receiptLife153({kind:"victory",enemyId:"mavka"},life),undefined);
 assert.equal(receiptLife153({kind:"defeat",enemyId:"gatekeeper"},life),undefined);
 assert.deepEqual(receiptLife153({kind:"defeat",enemyId:"mavka"},life),life);
});
test("artistic result renders real cause, wounds, losses, loot, XP and next objective only when supplied",async()=>{
 const require=createRequire(new URL("../frontend/package.json",import.meta.url));
 const {createServer}=await import(require.resolve("vite"));
 const {createElement}=require("react"),{renderToStaticMarkup}=require("react-dom/server");
 const vite=await createServer({root:fileURLToPath(new URL("../frontend/",import.meta.url)),configFile:false,
  esbuild:{jsx:"automatic"},optimizeDeps:{noDiscovery:true,include:[]},server:{middlewareMode:true,ws:false},appType:"custom"});
 try{
  const {BattleReceipt153}=await vite.ssrLoadModule("/src/sparks153/BattleReceipt153.tsx");
  const mark=p=>renderToStaticMarkup(createElement(BattleReceipt153,p));
  const defeat=mark({receipt:{kind:"defeat",enemyId:"mavka"},life,note:"Ты вернулся в схрон.",objective:"Осмотреть рану"});
  for(const copy of ["Мавка","Гибель","искра","Решающий удар Мавки","Сухой сук","−2","−3 прочности","Осмотреть рану"])assert.match(defeat,new RegExp(copy));
  assert.doesNotMatch(defeat,/Опыт|aria-label="Добыча"/);
  const win=mark({receipt:{kind:"victory",enemyId:"gatekeeper",experience:3,loot:[{code:"dry_branch",name:"Сухой сук",quantity:1}]}});
  assert.match(win,/Гатейник/);assert.match(win,/Добыча/);assert.match(win,/Опыт.*\+3/);
  const retreat=mark({receipt:{kind:"retreat",enemyId:"mavka"},life});
  assert.doesNotMatch(retreat,/Гибель|искра|Добыча|Опыт|Решающий удар/);
 }finally{await vite.close();}
});
