import assert from 'node:assert/strict';import fs from 'node:fs';import crypto from 'node:crypto';
import {normalizeRig179d} from '../frontend/src/combat061/hero179dModel.ts';import {normalizeGrip189,gripVariant189} from '../frontend/src/combat061/hero179dGrip.ts';
const root=new URL('../frontend/public/assets/',import.meta.url),read=p=>JSON.parse(fs.readFileSync(new URL(p,root),'utf8'));
const base=normalizeRig179d(read('hero179d/male.json'),'male'),raw=read('hero189-grip/wanderer.json');assert.ok(base&&normalizeGrip189(raw,base));
const img=fs.readFileSync(new URL('hero189-grip/wanderer.webp',root));assert.equal(crypto.createHash('sha256').update(img).digest('hex'),raw.atlas.sha256);assert.equal(img.length,raw.atlas.bytes);assert.equal(raw.atlas.width*raw.atlas.height*4,393216);
let checks=0;
for(const f of [v=>v.model='female',v=>v.preset='preset_m_hunter_0',v=>v.baseSha256='0'.repeat(64),v=>v.unchangedSocket[0]++,v=>v.wristPivot[0]++,v=>v.atlas.width++,v=>v.atlas.src='../x.webp',v=>v.atlas.bytes=1e6,v=>v.atlas.sha256='bad',v=>v.cells.pop(),v=>v.cells[0].layer='front',v=>v.cells[1].rect=v.cells[0].rect,v=>v.cells[0].origin=[0,0],v=>v.cells[0].rect=[0,0,500,500]]){const copy=structuredClone(raw);f(copy);assert.equal(normalizeGrip189(copy,base),null);checks++;}
for(const m of ['hunter','female','fisher','herbalist','guardsman','fisherman','craftsman','leatherworker']){assert.equal(normalizeGrip189(raw,normalizeRig179d(read(`hero179d/${m}.json`),m)),null);checks++;}
for(const [code,variant] of [[undefined,'fist'],['knotted_cudgel','club'],['iron_cleaver','cleaver'],['ember_brand','long'],['hunter_spear','long'],['polearm_pike',undefined],['marsh_crusher',undefined],['bark_buckler',undefined],['spiked_club',undefined]]){assert.equal(gripVariant189(code),variant);checks++;}
console.log(`Grip189 exact manifest/hash and rejection checks ${checks}; no geometry mutation, decoded 393216 B.`);
