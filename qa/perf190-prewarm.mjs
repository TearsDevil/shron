import assert from 'node:assert/strict';
import {test} from 'node:test';
import {shouldWarmMireCover190} from '../frontend/src/mire063/prewarm190.ts';
test('current Mire chapter and legacy snapshots warm exactly as before',()=>{assert.equal(shouldWarmMireCover190('mire',false),true);assert.equal(shouldWarmMireCover190(undefined,false),true);});
test('other chapters do not fetch the speculative Mire cover',()=>{for(const id of ['hearth','ridge','butchery','graveyard','smeltery','memory','herbalist','starosta','shrine','leshy'])assert.equal(shouldWarmMireCover190(id,false),false,id)});
test('a resumed old expedition keeps prior warm behavior even if campaign advances',()=>{for(const id of [undefined,'mire','graveyard','leshy'])assert.equal(shouldWarmMireCover190(id,true),true);});
