/** Re-use the signed 166 natural harness. Economy-only observation and seeking
 * two early rags; no state fixtures, health/loot/combat overrides or shortcuts.
 */
import assert from 'node:assert/strict';
import {randomUUID} from 'node:crypto';
import {readFileSync,writeFileSync,unlinkSync} from 'node:fs';
const original=new URL('./equipment160_natural.mjs',import.meta.url);
const temporary=new URL(`./.economy167-${randomUUID()}.mjs`,import.meta.url);
let text=readFileSync(original,'utf8');
function replace(before,after){assert.ok(text.includes(before),'Natural harness changed: '+before);text=text.replace(before,after)}
replace('bog_oak:1};','bog_oak:1,rags:2};');
replace('if(!next)break;await v(next);\n }',`if(!next)break;
  const prior=e.bag?.rags?.qty??0,event=e.event?.title??null;await v(next);
  const found=main.edge?.bag?.rags?.qty??0;
  if(found>prior)proof("economy167_rags_source",{location:which,event,action:next,before:prior,after:found,trips:metrics.trips});
 }`);
replace('proof("boss_preparation",{trips:metrics.trips','proof("boss_preparation",{rags:await amount("rags"),trips:metrics.trips');
writeFileSync(temporary,text,{flag:'wx'});
try{await import(temporary.href)}finally{unlinkSync(temporary)}
