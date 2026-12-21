import assert from "node:assert/strict";
import {createServer} from "node:http";
import {mkdtemp,readFile,rm,writeFile} from "node:fs/promises";
import {tmpdir} from "node:os";
import {basename,join} from "node:path";
import {fileURLToPath,pathToFileURL} from "node:url";
import {chromium} from "playwright-core";

const frontend=fileURLToPath(new URL("../frontend/",import.meta.url));
const dir=await mkdtemp(join(frontend,".pixi139-"));
const out=await mkdtemp(join(tmpdir(),"shron-pixi139-"));
let browser,server;
try {
  await writeFile(join(dir,"index.html"),'<meta charset="utf-8"><body><script type="module" src="./fixture.ts"></script></body>');
  await writeFile(join(dir,"fixture.ts"),`
    import {Application,Sprite,Texture} from "pixi.js";
    import {destroyPixiScene139} from "../src/game/destroyPixiScene139";
    async function init(){
      const app=new Application();
      await app.init({width:64,height:64,autoStart:false,preference:["canvas"]});
      return app;
    }
    const a=await init(), b=await init();
    document.body.append(a.canvas,b.canvas);
    for(let i=0;i<24;i++){
      const sprite=new Sprite(Texture.WHITE);
      sprite.blendMode=i%2?"add":"normal";
      sprite.position.set(i,0);a.stage.addChild(sprite);
    }
    a.render();
    for(const child of a.stage.removeChildren())child.destroy();
    a.render();
    const actor=new Sprite(Texture.WHITE);actor.width=12;actor.height=12;b.stage.addChild(actor);b.render();
    const before=b.stage.renderGroup.instructionSet.instructions.find(i=>i.action==="startBatch");
    if(!before?.batcher)throw Error("Fixture failed to construct the survivor's active batch");
    const legacy=new URLSearchParams(location.search).has("legacy");
    if(legacy)a.destroy(true,{children:true});else destroyPixiScene139(a);
    const result={batcherCleared:before.batcher===null,canvasCount:document.querySelectorAll("canvas").length,frames:0,error:null};
    try {
      for(let i=0;i<3;i++){actor.position.x=i;b.render();result.frames++;}
    } catch (e) {result.error=String(e);}
    destroyPixiScene139(b);
    window.result139=result;
  `);
  const vite=await import(pathToFileURL(join(frontend,"node_modules/vite/dist/node/index.js")).href);
  await vite.build({root:frontend,configFile:join(frontend,"vite.config.ts"),publicDir:false,logLevel:"silent",
    build:{target:"es2022",outDir:out,rollupOptions:{input:join(dir,"index.html")}}});
  server=createServer(async(req,res)=>{
    const path=new URL(req.url,"http://127.0.0.1").pathname;
    try{
      const data=await readFile(join(out,path==="/"?basename(dir)+"/index.html":"assets/"+basename(path)));
      res.writeHead(200,{"content-type":path==="/"?"text/html":"text/javascript"}).end(data);
    }catch{res.writeHead(404).end();}
  });
  await new Promise(resolve=>server.listen(0,"127.0.0.1",resolve));
  browser=await chromium.launch({executablePath:process.env.CHROME,args:["--no-sandbox","--disable-dev-shm-usage"]});
  const base="http://127.0.0.1:"+server.address().port+"/";
  async function run(legacy){
    const page=await browser.newPage();const errors=[];
    page.on("pageerror",error=>errors.push(error.stack??error.message));
    try{
      await page.goto(base+(legacy?"?legacy":""));
      const handle=await page.waitForFunction(()=>window.result139,{},{timeout:20000}).catch(e=>{throw Error(errors.join("\n")||String(e));});
      return await handle.jsonValue();
    }finally{await page.close();}
  }
  const legacy=await run(true);
  assert.equal(legacy.batcherCleared,true);
  assert.equal(legacy.canvasCount,1);
  assert.match(legacy.error,/null.*geometry/);
  const fixed=await run(false);
  assert.deepEqual(fixed,{batcherCleared:false,canvasCount:1,frames:3,error:null});
  console.log("Pixi scene ownership:",JSON.stringify({legacy,fixed}));
}finally{
  await browser?.close();
  if(server)await new Promise(resolve=>server.close(resolve));
  await Promise.all([rm(dir,{recursive:true,force:true}),rm(out,{recursive:true,force:true})]);
}
