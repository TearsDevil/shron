import assert from "node:assert/strict";
import {createHmac} from "node:crypto";
import {execFileSync} from "node:child_process";
import {chromium,request} from "playwright-core";

const origin=process.env.SHRON_CHEST153_ORIGIN??"http://127.0.0.1:58453";
const db=new URL(process.env.DATABASE_URL);
const bot="123456:LOCAL_TEST_BOT";
assert.equal(process.env.APP_ENV,"development");
assert.equal(process.env.BOT_TOKEN,bot);
assert.equal(db.hostname,"127.0.0.1");
assert.equal(db.pathname,"/shron_chest153");
assert.equal(new URL(origin).hostname,"127.0.0.1");
const api=await request.newContext({baseURL:origin});
const init=new URLSearchParams({auth_date:String(Math.floor(Date.now()/1000)),user:JSON.stringify({id:1701530001,first_name:"Лесник"})});
const key=createHmac("sha256","WebAppData").update(bot).digest();
init.set("hash",createHmac("sha256",key).update([...init].sort().map(([k,v])=>k+"="+v).join("\n")).digest("hex"));
const auth=await api.post("/auth/telegram",{data:{init_data:init.toString()}});
assert.equal(auth.status(),200,await auth.text());
const login=await auth.json();
execFileSync(process.env.PYTHON??"python",["qa/chest153_seed.py",login.snapshot.me.id]);
const fresh=await api.get("/hut/snapshot",{headers:{Authorization:"Bearer "+login.access_token}});
assert.equal(fresh.status(),200,await fresh.text());
const before=await fresh.json();
assert.ok(before.hut.bulk_deposit_materials?.dry_branch>=2);
const portable=process.env.SHRON_PORTABLE_CHROME?(await import("@sparticuz/chromium")).default:null;
const browser=await chromium.launch({
 executablePath:portable?await portable.executablePath():process.env.CHROME??"/usr/bin/chromium",
 args:portable?portable.args.filter(x=>x!=="--single-process"):["--no-sandbox","--disable-dev-shm-usage","--enable-unsafe-swiftshader"],
});
try{
 const ctx=await browser.newContext({viewport:{width:320,height:568},isMobile:true,hasTouch:true,deviceScaleFactor:1});
 await ctx.route("https://telegram.org/**",r=>r.fulfill({body:""}));
 await ctx.route("https://fonts.googleapis.com/**",r=>r.fulfill({body:""}));
 await ctx.addInitScript(data=>{window.Telegram={WebApp:{
  initData:data,platform:"ios",isActive:true,ready(){},expand(){},isVersionAtLeast(){return true},
  setHeaderColor(){},setBackgroundColor(){},setBottomBarColor(){},disableVerticalSwipes(){},requestFullscreen(){},onEvent(){},offEvent(){},
 }};},init.toString());
 const page=await ctx.newPage(), posted=[], errors=[];
 page.setDefaultTimeout(16000);
 const isDeposit=r=>r.method()==="POST"&&new URL(r.url()).pathname==="/hut/community";
 page.on("request",r=>{if(isDeposit(r))posted.push(r.postDataJSON());});
 page.on("pageerror",error=>errors.push(error.message));
 await page.goto(origin,{waitUntil:"domcontentloaded"});
 await page.locator(".fixture.chest").click();
 const chest=page.getByRole("dialog",{name:"Общий ларь"});
 const bagTab=chest.getByRole("button",{name:"Рюкзак",exact:true});
 await bagTab.click();
 const bag=chest.getByLabel("Материалы рюкзака");
 const branch=bag.getByRole("button",{name:/^Сухой сук ×/i}), rags=bag.getByRole("button",{name:/^Ветошь ×/i});
 await branch.click();
 await rags.click();
 assert.equal(await branch.getAttribute("aria-pressed"),"true");
 assert.equal(await rags.getAttribute("aria-pressed"),"true");
 assert.equal(await bag.getByRole("button",{name:/дубина/i}).count(),0);
 const selectedCount=before.hut.bulk_deposit_materials.dry_branch+before.hut.bulk_deposit_materials.rags;
 const selected=chest.getByRole("button",{name:new RegExp("Положить выбранное · "+selectedCount+" шт.")});
 const all=chest.getByRole("button",{name:/Положить всё/});
 assert.ok(await chest.locator(".chest096-bulk-actions button").evaluateAll(buttons=>buttons.every(b=>b.getBoundingClientRect().height>=44&&b.scrollWidth<=b.clientWidth+1)));
 const confirm=page.getByRole("dialog",{name:"Перенести материалы в общий ларь?"});
 await selected.click();
 await confirm.getByRole("button",{name:"Отмена"}).click();
 assert.equal(posted.length,0);
 async function deposit(button){
  await button.click();
  const response=page.waitForResponse(r=>isDeposit(r.request()));
  await confirm.getByRole("button",{name:"Положить в ларь"}).click();
  const done=await response;
  assert.equal(done.status(),200,await done.text());
  return (await done.json()).snapshot;
 }
 const part=await deposit(selected);
 assert.equal(posted.length,1);
 assert.deepEqual(posted[0].quantities,{dry_branch:before.hut.bulk_deposit_materials.dry_branch,rags:before.hut.bulk_deposit_materials.rags});
 await branch.waitFor({state:"detached"});
 await rags.waitFor({state:"detached"});
 assert.equal(part.hut.shared_storage.dry_branch,(before.hut.shared_storage.dry_branch??0)+posted[0].quantities.dry_branch);
 const last=await deposit(all);
 assert.equal(posted.length,2);
 assert.deepEqual(posted[1].quantities,part.hut.bulk_deposit_materials);
 assert.deepEqual(last.hut.bulk_deposit_materials,{});
 assert.ok(last.me.inventory.some(x=>x.template_code==="knotted_cudgel"));
 await bag.getByText("В сумке нет материалов").waitFor();
 await chest.getByRole("button",{name:"Ларь",exact:true}).click();
 await chest.getByRole("button",{name:new RegExp("Сухой сук ×"+last.hut.shared_storage.dry_branch)}).waitFor();
 assert.deepEqual(errors,[]);
 console.log("320×568 signed chest: selected/all, zero requests on cancel, one request per transfer, both inventories refreshed, equipment untouched");
}finally{
 await browser.close();
 await api.dispose();
}
