import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {createRequire} from 'node:module';
import {dirname,resolve} from 'node:path';
import {fileURLToPath,pathToFileURL} from 'node:url';
const root=resolve(dirname(fileURLToPath(import.meta.url)),'../frontend');
const requireVite=createRequire(resolve(root,'package.json'));
const {createServer}=await import(pathToFileURL(requireVite.resolve('vite').replace(/index\.cjs$/,'dist/node/index.js')));
const vite=await createServer({root,optimizeDeps:{noDiscovery:true,include:[]},server:{middlewareMode:true,ws:false}});
try{
 const {canonicalHero179,normalizeHeroBodies179,heroPresets179}=await vite.ssrLoadModule('/src/combat061/HeroBody179.tsx');
 const actual=JSON.parse(await readFile(new URL('../frontend/public/assets/hero179c/manifest.json',import.meta.url),'utf8'));
 assert.deepEqual(normalizeHeroBodies179(actual),actual.bodies);
 assert.equal(Object.keys(heroPresets179).length,9);
 for(const [preset,gender] of Object.entries(heroPresets179)){
  assert.equal(canonicalHero179(gender.toLowerCase(),preset),preset);
  assert.equal(canonicalHero179(gender==='MALE'?'female':'male',preset),undefined);
  assert.equal(canonicalHero179(undefined,preset),undefined);
 }
 assert.equal(canonicalHero179('male','unknown'),undefined);
 const f='preset_f_scout_0',m='preset_m_wanderer_0';
 for(const patch of [{gender:'MALE'},{src:'../body.webp'},{width:10000},{sha256:'broken'},{ground:[0,99]},{ground:[3,480]},{bytes:0}]){
  const bad=structuredClone(actual);Object.assign(bad.bodies[f],patch);assert.equal(normalizeHeroBodies179(bad),null,'reject '+JSON.stringify(patch));
 }
 const swap=structuredClone(actual);swap.bodies[m]=swap.bodies[f];assert.equal(normalizeHeroBodies179(swap),null);
 const extra=structuredClone(actual);extra.bodies.preset_m_hunter_0={...actual.bodies[m],src:'body_preset_m_hunter_0.webp'};assert.equal(normalizeHeroBodies179(extra),null);
 console.log('179C exact identity: all 9 saved/legacy presets, gender mismatch, unknown, unapproved body, path, digest and ground checks PASS');
}finally{await vite.close()}
