import test from 'node:test';import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import ts from '../../frontend/node_modules/typescript/lib/typescript.js';
const root=new URL('../../',import.meta.url);
const code=readFileSync(new URL('frontend/src/ui/itemArt243.ts',root),'utf8');
const converted=ts.transpileModule(code,{compilerOptions:{target:ts.ScriptTarget.ES2022,module:ts.ModuleKind.ESNext}}).outputText;
const {giftIcon243,giftNames243,storyMotif243}=await import('data:text/javascript;base64,'+Buffer.from(converted).toString('base64'));
const files=JSON.parse(readFileSync(new URL('qa/items243/assets.json',root))).files;
const gifts=files.filter(x=>x.file.startsWith('items243-private/story_marineris_'));
const motifs=files.filter(x=>x.file.startsWith('items243-private/motif_'));
test('all six exact native gifts; all 24 known motif paths; no arbitrary asset URLs',()=>{
 assert.equal(gifts.length,6);assert.equal(motifs.length,24);
 for(const g of gifts){const code=g.file.split('/')[1].replace('.webp','');assert.equal(giftIcon243(code),'/assets/'+g.file);assert.ok(giftNames243[code])}
 for(const x of motifs)assert.equal(storyMotif243('/assets/'+x.file),true,x.file);
 for(const x of ['__proto__','constructor','prototype','story_marineris_fake','motif_aksinya_bone_comb','felix_lucky_coin','../../secret','/assets/items243-private/story_marineris_thread.webp'])assert.equal(giftIcon243(x),null);
 for(const x of ['https://outside.invalid/asset.webp','/assets/items243-private/../motif_ustinya_bread.webp','/assets/items243-private/motif_felix_lucky_coin.webp','/assets/items243-private/motif_devil_pass.webp','/assets/items243-private/story_marineris_brooch.webp'])assert.equal(storyMotif243(x),false);
});
