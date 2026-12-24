// No generated or placeholder graphics required. Exercise exact URL selection
// with symbolic strings, not browser downloads or artificial game assets.
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {createRequire} from "node:module";
const req=createRequire(new URL("../frontend/package.json",import.meta.url));
const esbuild=req("esbuild");
const source=readFileSync(new URL("../frontend/src/grave173/runeArtContract193.ts",import.meta.url),"utf8");
const {code}=esbuild.transformSync(source,{loader:"ts",format:"esm"});
const {selectRuneArt193}=await import("data:text/javascript;base64,"+Buffer.from(code).toString("base64"));
const rift="./art193/rift.webp",proof="./art193/counterseal.webp";
const notches="./art193/two-notches.webp";
const files={[rift]:"P0",[proof]:"P1",[notches]:"P2"};
const state=(step,clues=[],away=true)=>({step,away,clues:clues.map(id=>({id}))});
for(const step of ["intro","records","route","paused","report","complete"]){
 assert.equal(selectRuneArt193(state(step),files),undefined);
}
assert.equal(selectRuneArt193(state("rift"),files),"P0");
assert.equal(selectRuneArt193(state("compare",["rift"]),files),"P1");
assert.equal(selectRuneArt193(state("compare"),files),"P0");
assert.equal(selectRuneArt193(state("decision",["rift"]),files),"P0");
assert.equal(selectRuneArt193(state("decision",["rift","counterseal"]),files),"P2");
assert.equal(selectRuneArt193(state("compare",["rift","counterseal"]),files),"P1");
assert.equal(selectRuneArt193(state("rift",["rift","counterseal"]),files),"P0");
assert.equal(selectRuneArt193(state("decision",["rift","counterseal"]),{[rift]:"P0",[proof]:"P1"}),"P0");
assert.equal(selectRuneArt193(state("decision",["counterseal"]),files),"P0");
assert.equal(selectRuneArt193(state("decision",["rift","counterseal"],false),files),undefined);
assert.equal(selectRuneArt193(state("decision",["rift","counterseal"]),{[rift]:"P0"}),"P0");
for(const step of ["rift","compare","decision"]){
 assert.equal(selectRuneArt193(state(step,["rift","counterseal"]),{}),undefined);
}
console.log("IX optional art: no prefetch/no missing assets, preliminary slab gated by inspection; two notches gated by authoritative proof; fallback retained");
