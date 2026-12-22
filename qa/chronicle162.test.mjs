import test from "node:test";
import assert from "node:assert/strict";
import {miniature162,significant162} from "../frontend/src/chronicle158/entryArt162.ts";

test("recognized server boss title, including cooperative victory, uses only its own illustration",()=>{
 assert.equal(miniature162({kind:"boss",subject:"Гатейник",landmark:true}),"11_gatekeeper_fall");
 assert.equal(miniature162({kind:"victory",subject:"Глухой Звонарь"}),"12_bellringer_silence");
});
test("private/redacted boss cannot be guessed from text, any field besides explicit title, or landmark",()=>{
 const unknown={kind:"boss",landmark:true,text:"Гатейник",id:"story_gatekeeper",actors:[{name:"Гатейник"}]};
 assert.equal(miniature162(unknown),undefined);
 assert.ok(significant162(unknown)); // Generic detail, no private creature art.
 assert.equal(miniature162({...unknown,subject:"Звонарь"}),undefined);
 assert.equal(miniature162({kind:"death",subject:"Гатейник"}),undefined);
});
test("rescue is supported; ambiguous death, resurrection and rare discovery remain generic",()=>{
 assert.equal(miniature162({kind:"rescue"}),"13_survivor_rescue");
 for(const kind of ["death","return","rare","adventure","discovery","arrival","craft","hunt"]){
   assert.equal(miniature162({kind,landmark:true,subject:"Последняя искра"}),undefined);
 }
});
test("only significant confirmed kinds or landmark entries open elaborate detail",()=>{
 assert.ok(significant162({kind:"death"}));
 assert.ok(significant162({kind:"rescue"}));
 assert.ok(significant162({kind:"discovery",landmark:true}));
 assert.equal(significant162({kind:"arrival",landmark:false}),false);
});
