import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {chromium} from "playwright-core";

// Computed styles in Chromium, without accessing any save or server.
const css=readFileSync(new URL("../frontend/src/styles/hearth.css",import.meta.url),"utf8");
const browser=await chromium.launch({
  executablePath:process.env.CHROME||"/usr/bin/chromium",
  args:["--no-sandbox","--disable-dev-shm-usage"],
});
try {
  for (const [width,height] of [[320,568],[390,844],[402,874]]) {
    const page=await browser.newPage({viewport:{width,height},isMobile:true,hasTouch:true});
    await page.setContent(`<!doctype html><meta charset="utf-8"><style>${css}</style>
<div class="hearth-scene layered day" data-fire="burning"><span class="stove-mouth"><img alt=""></span></div>
<div class="hearth-scene layered night" data-fire="dying"><span class="stove-mouth"><img alt=""></span></div>`);
    const getStyles=()=>page.evaluate(()=>{
      const normal=getComputedStyle(document.querySelector('[data-fire=burning] img'));
      const dying=getComputedStyle(document.querySelector('[data-fire=dying] img'));
      const mask=getComputedStyle(document.querySelector('.stove-mouth'));
      return {animation:normal.animationName, ember:dying.animationName, opacity:dying.opacity,
        masked:mask.clipPath!=='none'&&mask.overflow==='hidden'};
    });
    const still={ember:"none",opacity:"0.65",masked:true};
    assert.deepEqual(await getStyles(),{...still,animation:"fire"});
    await page.emulateMedia({reducedMotion:"reduce"});
    assert.deepEqual(await getStyles(),{...still,animation:"none"});
    await page.close();
  }
  console.log("HEARTH074: burning, dying, clipping and reduced motion verified at all three mobile sizes");
} finally {await browser.close()}
