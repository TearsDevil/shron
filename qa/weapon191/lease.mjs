/** Exercise the exact production propLease closure with deterministic fake I/O.
 * No network/canvas allocations; only its own resource ownership logic. */
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {stripTypeScriptTypes} from 'node:module';
import {propVariants189,isProp189,visualProp189} from '../../frontend/src/combat061/prop189.ts';
const src=readFileSync(new URL('../../frontend/src/combat061/hero179d.tsx',import.meta.url),'utf8');
const assetName='160_grip_club',asset=propVariants189[assetName]; const baseURL='/canonical.webp';
const assetBytes=readFileSync(new URL('../../frontend/public'+asset.url,import.meta.url));
const specs=JSON.parse(readFileSync(new URL('./contract.json',import.meta.url),'utf8'));
const start=src.indexOf('const propPages=');const end=src.indexOf('// A single optional fitted page',start);assert(start>=0&&end>start);
const stripped=stripTypeScriptTypes(src.slice(start,end),{mode:'strip'});
const activeStart=src.indexOf('function activeCode('),activeEnd=src.indexOf('const wardrobeCode180',activeStart);assert(activeStart>=0&&activeEnd>activeStart);
const activeCode=new Function('visualProp189','held118',stripTypeScriptTypes(src.slice(activeStart,activeEnd))+'\nreturn activeCode;')(visualProp189,Object.fromEntries(Object.values(specs).map(s=>[s.base,{}])));
for(const [id,s] of Object.entries(specs)){assert.equal(activeCode({code:s.base,condition:1,visualVariant189:id}),id);assert.equal(activeCode({code:s.base,condition:0,visualVariant189:id}),undefined);}
let lastUrl,fetchCount=0,decodeCount=0,disposeCount=0,controller,lateDecode,allowForeground=true,mode='ok';const timers=new Set();
const fakeWindow={setTimeout(fn,ms){assert.equal(ms,6000);const timer={fn};timers.add(timer);return timer;},clearTimeout(t){assert(timers.delete(t));}};
const page=(width=asset.width,height=asset.height)=>({width,height,dispose(){disposeCount++;}});
const fetch=async (url,{signal})=>{fetchCount++;controller=signal;lastUrl=url;if(url===baseURL)return {ok:true,headers:new Headers({'content-type':'image/webp'}),blob:async()=>new Blob([assetBytes])};assert.equal(url,asset.url);switch(mode){case 'wrong-mime':return {ok:true,headers:new Headers({'content-type':'image/png'})};case 'missing':return {ok:false,headers:new Headers()};case 'huge':return {ok:true,headers:new Headers({'content-type':'image/webp'}),blob:async()=>new Blob([new Uint8Array(512*1024+1)])};default:return {ok:true,headers:new Headers({'content-type':'image/webp'}),blob:async()=>new Blob([mode==='bad-hash'?new Uint8Array([0]):assetBytes])};}};
const decode=async()=>{decodeCount++;if(lastUrl===baseURL)return page(128,128);if(mode==='late')return new Promise(resolve=>{lateDecode=resolve;});if(mode==='oversize')return page(513,256);if(mode==='wrong-dim')return page(asset.width+1,asset.height);return page();};
const {propLease,propPages}=new Function('propArt','awaitCombatForeground138','window','fetch','contentAsset147','decode','crypto','isProp189','propVariants189',stripped+'\nreturn {propLease,propPages};')((code)=>isProp189(code)?propVariants189[code]:{url:baseURL},async signal=>allowForeground&&!signal.aborted,fakeWindow,fetch,x=>x,decode,globalThis.crypto,isProp189,propVariants189);
let lifecycleCases=0;
for(let i=0;i<5;i++){
 mode='ok';const a=propLease(assetName),b=propLease(assetName);assert.equal(a.promise,b.promise);await a.promise;assert.equal(propPages.size,1);const before=disposeCount;a.release();a.release();assert.equal(disposeCount,before);b.release();b.release();assert.equal(disposeCount,before+1);assert.equal(propPages.size,0);assert(controller.aborted||propPages.size===0);assert.equal(timers.size,0);lifecycleCases++;
}
assert.equal(fetchCount,5);assert.equal(decodeCount,5);
for(const failure of ['wrong-mime','missing','huge','bad-hash','oversize','wrong-dim']){
 mode=failure;const beforeD=decodeCount,beforeP=disposeCount;const a=propLease(assetName);const value=await a.promise;assert.equal(value.code,assetName);assert.equal(value.resolvedCode,asset.base);assert.equal(value.art.url,baseURL);a.release();assert.equal(propPages.size,0);assert.equal(timers.size,0);assert.equal(decodeCount-beforeD,['oversize','wrong-dim'].includes(failure)?2:1);assert.equal(disposeCount-beforeP,decodeCount-beforeD);lifecycleCases++;
}
allowForeground=false;const beforeF=fetchCount;const hidden=propLease(assetName);await assert.rejects(hidden.promise);hidden.release();assert.equal(fetchCount,beforeF);assert.equal(propPages.size,0);assert.equal(timers.size,0);lifecycleCases++;
allowForeground=true;mode='late';const l=propLease(assetName);while(!lateDecode) await new Promise(resolve=>setImmediate(resolve));const before=disposeCount;l.release();assert(controller.aborted||propPages.size===0);lateDecode(page());await assert.rejects(l.promise);assert.equal(disposeCount,before+1);assert.equal(propPages.size,0);assert.equal(timers.size,0);lifecycleCases++;
console.log(JSON.stringify({lifecycleCases,fetchCount,decodeCount,disposeCount,remainingLeases:propPages.size,remainingTimers:timers.size,acceptedClubBytes:assetBytes.length,acceptedClubDecodedBytes:asset.width*asset.height*4,futureMaxEach:512*512*4,futureMaxTwoDifferent:2*512*512*4,note:'Existing production lease with mocked I/O and actual signed club bytes; real Gemini/Iphone acceptance remains pending.'}));
