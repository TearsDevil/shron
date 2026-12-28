import test from "node:test";
import assert from "node:assert/strict";
import {visibleReply,reconcileLetterHistory,admitLetterDelta,countUnread,markViewed} from "../frontend/src/community220/readCursor.ts";
const msg=(seq,id,sender='a',replyTo)=>({seq,id,sender,name:sender,text:id,at:seq,...(replyTo?{replyTo}:{})});
const original=msg(1,'first'),reply=msg(2,'second','b','first'),later=msg(3,'third','b');
test("quotes reference live, visible original, not stored text",()=>{
  assert.equal(visibleReply([original,reply],reply.replyTo,[]),original);
  assert.equal(visibleReply([original,reply],reply.replyTo,['a']),undefined);
  assert.equal(visibleReply([reply],reply.replyTo,[]),undefined);
  assert.equal(visibleReply([original,reply],undefined,[]),undefined);
});
test("authoritative reconnect removes missing original but preserves racing new frame",()=>{
  const fresh=reconcileLetterHistory([original,reply,later],{lines:[reply],through:2});
  assert.deepEqual(fresh,[reply,later]);
  assert.equal(admitLetterDelta(fresh,[original],2),fresh);
  assert.equal(admitLetterDelta(fresh,[reply,later],2),fresh);
  assert.deepEqual(admitLetterDelta(fresh,[msg(4,'new')],2),[reply,later,msg(4,'new')]);
});
test("quoted reply is one unread message, not two, and local hidden author remains unread-excluded",()=>{
  assert.deepEqual(countUnread([original,reply],{through:0,later:[]},'b',[]),[original]);
  assert.deepEqual(countUnread([original,reply],{through:0,later:[]},'b',['a']),[]);
  assert.deepEqual(markViewed({through:0,later:[]},[original,reply],new Set([2]),'b'),{through:0,later:[2]});
});
