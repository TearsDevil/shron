import {test} from 'node:test';
import assert from 'node:assert/strict';
import {exactItemArt710} from '../../frontend/src/ui/art710.ts';
import {cardArtwork708} from '../../frontend/src/card405/art.ts';
import {acceptedCardFeedback708} from '../../frontend/src/card405/feedback708.ts';
test('exact canonical boots only, no alias or unapproved staff',()=>{
 assert.equal(exactItemArt710('tikh_dry_boots'),'/assets/art710-approved/tikh_dry_boots.webp');
 assert.equal(exactItemArt710('tikh_dry_boots','tikh_dry_boots','tikh_dry_boots'),'/assets/art710-approved/tikh_dry_boots.webp');
 for(const code of ['ember_brand','marsh_boots','160_raven_boots','constructor','__proto__'])assert.equal(exactItemArt710(code),undefined);
 assert.equal(exactItemArt710('tikh_dry_boots','other'),undefined);
 assert.equal(exactItemArt710('tikh_dry_boots',undefined,'other'),undefined);
});
test('corrected images require actual source, never just command code',()=>{
 const weapon={weapon:'iron_cleaver',weaponUsable:true,shieldUsable:false,sourceRole:'weapon',sourceTemplate:'iron_cleaver'};
 for(const id of ['c454_021','c454_026']){
  assert.equal(cardArtwork708(id,weapon),'assets/art710-approved/'+id+'.webp');
  for(const x of [{weapon:'hunter_spear'},{weaponUsable:false},{sourceTemplate:'other'},{sourceRole:'body'},{sourceTemplate:undefined}])assert.equal(cardArtwork708(id,{...weapon,...x}),undefined);
 }
 const armor={...weapon,sourceRole:'armor',sourceTemplate:'hide_coat',armorUsable:true};
 assert.equal(cardArtwork708('parry',armor),'assets/art710-approved/parry.webp');
 for(const x of [{sourceRole:'body'},{armorUsable:false},{armorUsable:undefined},{sourceTemplate:undefined}])assert.equal(cardArtwork708('parry',{...armor,...x}),undefined);
});
test('receipt artwork captures authoritative before-image armor and weapon, not after state',()=>{
 const card={code:'parry',id:'1',name:'Отвести',sourceRole:'armor',sourceTemplate:'hide_coat'};
 const v={enemyName:'test',enemyHealth:20,health:10,block:0,turn:1,armorCondition:1,hand:[card],sources:{armor:{template:'hide_coat'}}};
 const a={revision:1,edge:{card431:v}};
 const b={revision:2,edge:{card431:{...v,hand:[],armorCondition:0,block:3}}};
 const p=acceptedCardFeedback708(a,b,'card431:play:1')?.played;
 assert.ok(p?.armorUsable);assert.equal(p.sourceRole,'armor');assert.equal(p.sourceTemplate,'hide_coat');
 assert.equal(acceptedCardFeedback708(a,b,'sync'),undefined);
 const notArmor={...v,armorCondition:0,hand:[{...card,sourceRole:'body'}]};
 const q=acceptedCardFeedback708({revision:1,edge:{card431:notArmor}},b,'card431:play:1')?.played;
 assert.equal(q.armorUsable,false);assert.equal(q.sourceRole,'body');
});
