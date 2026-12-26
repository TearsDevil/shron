import test from "node:test";
import assert from "node:assert/strict";
import {observe230} from "../../frontend/src/fate201/progress230Model.ts";

const state=(level,earned,unspent=earned)=>({level,xp:0,earned,unspent,guideSeen:false});
const tale={id:"ADV_209_FERRY",title:"Обратный перевоз"};

test("first snapshot does not pretend that existing level or tale is new",()=>{
 const {next,notices}=observe230(undefined,state(4,7),[tale]);
 assert.deepEqual(notices,[]);
 assert.deepEqual(next,{level:4,earned:7,known:[tale.id]});
});
test("authoritative level gain and newly observed tale announce once",()=>{
 const prior=observe230(undefined,state(4,7),[]).next;
 const {next,notices}=observe230(prior,state(5,9),[tale]);
 assert.deepEqual(notices.map(n=>n.kind),["level","tale"]);
 assert.match(notices[0].title,/5-й/);
 assert.match(notices[0].text,/\+2/);
 assert.match(notices[1].text,/Обратный перевоз/);
 const repeated=observe230(next,state(5,9,6),[tale]);
 assert.deepEqual(repeated.notices,[]);
 assert.equal(repeated.next,next); // no extra storage write on ordinary poll
});
test("out-of-order presentation cannot duplicate level or known tale; no hidden names",()=>{
 const current=observe230(undefined,state(6,11),[tale]).next;
 const stale=observe230(current,state(4,7),[]);
 assert.deepEqual(stale.notices,[]);
 assert.equal(stale.next,current);
 const later=observe230(stale.next,state(6,11),[tale]);
 assert.deepEqual(later.notices,[]);
 assert.equal(later.next,current);
 const visible=JSON.stringify(later);
 assert.doesNotMatch(visible,/Люди в волчьих шкурах|Покойник по найму|Я только посмотреть|luck/);
});

import {restoreNotices230,restoreObserved230,serializeNotices230} from "../../frontend/src/fate201/progress230Model.ts";

test("unseen level and tale survive a reload, but a delivered toast does not",()=>{
 const prior=observe230(undefined,state(4,7),[]).next;
 const raised=observe230(prior,state(5,9),[tale]);
 const saved=JSON.parse(JSON.stringify(serializeNotices230(raised.next,raised.notices)));
 assert.deepEqual(restoreObserved230(saved),raised.next);
 const reload=observe230(restoreObserved230(saved),state(5,9),[tale]);
 assert.deepEqual(reload.notices,[]);
 assert.deepEqual(restoreNotices230(saved,state(5,9),[tale]),raised.notices);
 assert.deepEqual(restoreNotices230(serializeNotices230(raised.next,[]),state(5,9),[tale]),[]);
});
test("stale guide, unknown tale and future level cannot be restored",()=>{
 const prior={level:4,earned:7,known:[]};
 const stale={...prior,pending:[{kind:"guide",text:"stale"}, {kind:"tale",storyId:"invented"}, {kind:"level",level:20,gain:2}]};
 assert.deepEqual(restoreNotices230(stale,state(4,7),[tale]),[]);
});
