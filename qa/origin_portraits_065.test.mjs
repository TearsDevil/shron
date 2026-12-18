import assert from "node:assert/strict";
import test from "node:test";
import { existsSync, readFileSync, readdirSync } from "node:fs";
import { createHash } from "node:crypto";
import { approvedOriginPortrait as resolve, originPortraitIds as ids } from "../frontend/src/art/origin-portrait-contract.ts";

const readJson=(file)=>JSON.parse(readFileSync(new URL(file,import.meta.url),"utf8"));
const pairs=ids.flatMap(id=>["M","F"].map(sex=>[id,sex]));
const key=(id,sex)=>`${id}-${sex}`;
const dir="../frontend/src/art/origin-portraits/";
const path=(id,sex)=>`./origin-portraits/${key(id,sex)}.webp`;

test("the optional keys match precisely the six actual saved origins",()=>{
    const stored=readJson("../game_data/origins.json").backgrounds.map(x=>x.id);
    assert.deepEqual([...ids].sort(),stored.sort());
    assert.equal(new Set(pairs.map(([id,sex])=>key(id,sex))).size,12);
});

test("each approved gender and origin has its own compiled art; missing and unapproved are not substituted",()=>{
    const files=Object.fromEntries(pairs.map(([id,sex])=>[path(id,sex),"/assets/test-"+key(id,sex)+".webp"]));
    const keys=pairs.map(([id,sex])=>key(id,sex));
    for(const [id,sex] of pairs){
        assert.equal(resolve(id,sex,keys,files),files[path(id,sex)]);
        assert.equal(resolve(id,sex,[],files),undefined);
        assert.equal(resolve(id,sex,keys,{}),undefined);
    }
    assert.equal(resolve("peasant","M",["peasant-M"],{"./origin-portraits/peasant-M.webp":"external"}),undefined);
    assert.equal(resolve("hunter","other",["hunter-other"],{"./origin-portraits/hunter-other.webp":"external"}),undefined);
    assert.equal(resolve("hunter","F",["hunter-M"],files),undefined);
});

test("checked-in manifest may name only reviewed local unique WebP files",()=>{
    const approval=readJson(dir+"approved.json");
    const expected=new Set(pairs.map(([id,sex])=>key(id,sex)));
    assert(Array.isArray(approval));
    assert.equal(new Set(approval).size,approval.length);
    assert.deepEqual(readdirSync(new URL(dir,import.meta.url)).filter(name=>/\.webp$/i.test(name)).sort(),
        approval.map(k=>k+".webp").sort(),"Do not bundle unreviewed portrait files");
    const digests=new Set();
    for(const k of approval){
        assert(expected.has(k),k+" is not a current origin/sex pair");
        const location=new URL(dir+k+".webp",import.meta.url);
        assert(existsSync(location),k+" must have its own WebP");
        const data=readFileSync(location);
        assert(data.subarray(0,4).equals(Buffer.from("RIFF"))&&data.subarray(8,12).equals(Buffer.from("WEBP")));
        assert(data.length<=120*1024,"Optimize each portrait to ≤120 KiB");
        const sha=createHash("sha256").update(data).digest("hex");
        assert(!digests.has(sha),"Identical portrait bytes cannot stand for two identities");
        digests.add(sha);
    }
});
