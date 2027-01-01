// Exact five 416x624 reviewed frame derivatives only. No reserve/master art.
// Release publication requires separate owner authority.
import {createHash} from 'node:crypto';
import {readFileSync,readdirSync} from 'node:fs';
import {resolve} from 'node:path';
const dir=resolve(process.argv[2]??'frontend/public/assets','card681-frames');
const manifest={
 'birch.webp':'0a93239b5469345772dd000e6646dfba8c0a142bf81d36ddb428812b5e55d3e7',
 'blades.webp':'1f45ad112513d4bfa717d61ea858b165619655657e33844791ec796ef7425bf0',
 'iron.webp':'2ff3334f7d97dfcfc09442db47afd3baf40910b318fe886fc2d7ac1d369dd09f',
 'rope.webp':'da8eb574532075b1fabd36048c242e0fde9ac2717d045b7273147b7d4834429f',
 'wax_seals.webp':'7a24c6eec4c1229ecb41e0d588911a57bef02c5169905f369296bc8d3397a608',
};
if(readdirSync(dir).sort().join('|')!==Object.keys(manifest).sort().join('|'))throw Error('Unexpected 681 frame derivative set');
for (const [file,sha] of Object.entries(manifest)) if(createHash('sha256').update(readFileSync(resolve(dir,file))).digest('hex')!==sha)throw Error('Frame mismatch '+file);
console.log('5/5 exact reviewed card-frame derivatives');
