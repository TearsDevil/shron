import assert from "node:assert/strict";
import test from "node:test";
import {sceneTextures136} from "../frontend/src/combat061/sceneTextures136.ts";

test("disposed renderer clears its own decoded image source; other scene and late loads are independent",async()=>{
 const images=[];
 class MockImage {
   src="";onload=null;onerror=null;removed=0;
   constructor(){images.push(this);}
   removeAttribute(){throw Error("broken image fallback must never be created");}
 }
 class ImageSource {constructor(o){this.resource=o.resource;}}
 class Texture {
   constructor(o){this.source=o.source;this.destroyed=0;}
   destroy(source){assert.equal(source,true);this.destroyed++;this.source.resource=null;}
 }
 globalThis.Image=MockImage;
 const a=sceneTextures136({ImageSource,Texture}),b=sceneTextures136({ImageSource,Texture});
 const a1=a.load("/assets/map/fog.webp");
 assert.equal(a.load("/assets/map/fog.webp"),a1);
 const b1=b.load("/assets/map/fog.webp"),a2=a.load("/assets/map/smoke.webp");
 assert.equal(images.length,3);
 images[0].onload();images[1].onload();
 const ta=await a1,tb=await b1;
 const late=images[2].onload;
 a.close();a.close();
 assert.equal(ta.destroyed,1);
 assert.match(images[0].src,/^data:image\/gif;base64,/,"release original image source, not just Texture");
 assert.equal(images[0].removed,0);
 assert.equal(tb.destroyed,0);
 assert.equal(images[1].src,"/assets/map/fog.webp");
 late();assert.equal(await a2,null);
 assert.equal(images[2].src,images[0].src);
 b.close();assert.equal(tb.destroyed,1);assert.equal(images[1].src,images[0].src);
});

import {releaseImage136} from "../frontend/src/combat061/releaseImage136.ts";
test("HTMLImage fallback lease replaces a decoded Blob source exactly once, never clearing it",()=>{
 let value="blob:fixture/decoded-page",writes=0;const image={get src(){return value},set src(v){value=v;writes++}};
 releaseImage136(image);releaseImage136(image);assert.match(value,/^data:image\/gif;base64,/);assert.equal(writes,1);
 const unloaded={src:""};releaseImage136(unloaded);assert.equal(unloaded.src,"");
});
