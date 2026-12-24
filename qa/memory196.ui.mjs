/** Helpers for real signed local browser playthroughs. No seeded observations / mocked routes. */
import assert from "node:assert/strict";
export const memoryRequests196=page=>{
 const calls=[];
 page.on("request",r=>{if(new URL(r.url()).pathname==="/chronicle158/memory")calls.push(r.method());});
 return calls;
};
async function bounds(page,locator){
 const width=page.viewportSize().width;
 await locator.scrollIntoViewIfNeeded();
 const rect=await locator.boundingBox();
 assert.ok(rect&&rect.x>=-1&&rect.x+rect.width<=width+1&&rect.height>=44,
 "Memory control is not touch accessible");
}
export async function inspectMemory196({page,api,headers,storyId,proof,label,expectedDecision,expectedEffect,calls,repeated=false}){
 const journey=page.locator(".travel094");
 const active=await journey.isVisible();
 const revision=active?await journey.getAttribute("data-adventure164-stage"):null;
 const visibleReturn=page.locator("dialog[data-return-outcome]");
 if(await visibleReturn.isVisible())await visibleReturn.getByRole("button",{name:"Закрыть",exact:true}).click();
 // First-time encounters have no predictive shortcut. Returning encounter appears only
 // after server-confirmed repeat; elsewhere the player can still deliberately open their book.
 const repeat=page.getByRole("button",{name:"Открыть память этой истории",exact:true});
 const before=calls.length;
 if(active&&repeated){
   assert.ok(await repeat.isVisible());await bounds(page,repeat);await repeat.click();
 }else if(active){
   assert.equal(await repeat.count(),0,"Repeat shortcut appeared on first encounter");
   const records=page.getByRole("button",{name:"Найденные записи",exact:true});
   await records.click();
 }else{
   await page.locator("footer.home button.book").click();
   await page.getByRole("button",{name:"Записи",exact:true}).click();
 }
 const book=page.locator("dialog.chron097-book");
 await book.waitFor();
 if(!repeated){
   assert.equal(calls.length,before,"Memory fetched before deliberate page open");
   const open=book.locator("[data-memory196-open]");
   await bounds(page,open);
   await open.click();
 }
 const memory=book.locator("[data-memory196-page]");
 await memory.waitFor();
 if(expectedDecision){
   const decision=memory.locator(`[data-memory196-choice="${expectedDecision}"]`).first();
   await decision.waitFor();
   assert.ok((await decision.innerText()).trim().length>20);
   await decision.scrollIntoViewIfNeeded();
   if(expectedEffect)assert.ok((await decision.innerText()).includes(expectedEffect));
 }else{
   await memory.locator(".memory196-unknown").waitFor();
   assert.equal(await memory.locator("[data-memory196-choice]").count(),0,"First visit should not contain invented historical outcomes");
 }
 assert.ok(calls.length>before);assert.ok(calls.every(m=>m==="GET"));
 assert.ok(await memory.evaluate(e=>e.scrollWidth<=e.clientWidth+2),"Memory horizontal overflow");
 assert.equal(await page.locator("dialog[open]").count(),1,"Nested dialog");
 const response=await api.get("/chronicle158/memory?limit=20&story="+encodeURIComponent(storyId),{headers});
 assert.equal(response.status(),200);
 const result=await response.json();
 assert.ok(!JSON.stringify(result).includes('"totalEndings"'));
 if(expectedDecision)assert.ok(result.items.some(item=>item.decision_id===expectedDecision&&item.observed.length>0));
 await page.screenshot({path:`${proof}/memory-${label}.png`});
 await book.getByRole("button",{name:"Закрыть",exact:true}).click();
 await book.waitFor({state:"detached"});
 if(active){await journey.waitFor();assert.equal(await journey.getAttribute("data-adventure164-stage"),revision);}
 return result;
}
