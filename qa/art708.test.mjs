import {test} from "node:test";
import assert from "node:assert/strict";
import {ambientArt708,ambientFrame708,ambientFit708} from "../frontend/src/card405/ambientArt708.ts";
import {cardArtwork708} from "../frontend/src/card405/art.ts";
const names=["Лесные упыри-следопыты","Погостные упыри","Одичавшие псы","Каменный сторож","Водяные упыри","Осквернённые стражи","Порождение разлома","Тени под затворами"];
test("native exact names only and common scale all poses at mobile geometries",()=>{
 for(const n of names){
  assert.ok(ambientArt708(n,true));assert.equal(ambientArt708(n,false),undefined);
  for(const [w,h] of [[320,80],[320,150],[390,260],[430,500]]){
   const frames=["idle","warning","attack","defeated"].map(p=>ambientFrame708(n,true,p));
   const styles=frames.map(f=>ambientFit708(f,w,h,w*.66,h*.90,.60,.62));
   assert.ok(styles.every(s=>s&&s.width===styles[0].width));
   for(let i=0;i<frames.length;i++){const f=frames[i],s=styles[i],k=s.width/512;
    assert.ok(s.left+f.bounds[0]*k>=-1&&s.top+f.bounds[1]*k>=-1&&s.left+f.bounds[2]*k<=w+1&&s.top+f.bounds[3]*k<=h+1);
   }
  }
 }
 for(const n of ["Гатейник","Болотный пиявочник","лесные упыри-следопыты","constructor","__proto__","Мерщик глубины"])assert.equal(ambientArt708(n,true),undefined);
 assert.equal(ambientFrame708(names[0],true,"constructor"),undefined);
});
test("new portraits require genuine weapon, retained existing card art",()=>{
 const source={weapon:"iron_cleaver",weaponUsable:true,shieldUsable:false};
 assert.equal(cardArtwork708("c454_022",source),"assets/card097/c454_022.webp");
 assert.equal(cardArtwork708("c454_031",source),undefined);
 assert.equal(cardArtwork708("c454_103",source),undefined);
 const spear={...source,weapon:"hunter_spear"};
 assert.equal(cardArtwork708("c454_031",spear),"assets/card097/c454_031.webp");
 assert.equal(cardArtwork708("c454_103",spear),"assets/card097/c454_103.webp");
 assert.equal(cardArtwork708("c454_103",{...spear,weaponUsable:false}),undefined);
 assert.equal(cardArtwork708("c454_002",source),"assets/card097/c454_002.webp");
 assert.equal(cardArtwork708("ward",source),undefined);
 assert.equal(cardArtwork708("ward",{...source,shieldUsable:true}),"assets/card097/ward.webp");
 assert.equal(cardArtwork708("memory489_service",source),undefined);
});
