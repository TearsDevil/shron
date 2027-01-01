// Eight owner-approved in-use ART022/023 workshop WebP from reviewed 627/645 runtime.
import {createHash} from 'node:crypto';
import {readFileSync,readdirSync} from 'node:fs';
import {resolve} from 'node:path';
const dir=resolve(process.argv[2],'workshop097');
const manifest={
  'chest_closed.webp':[22710,'f69d430cbd22c431ca5b6e00b8df3ed13172030057071ae80dda88423ab67f25'],
  'chest_open.webp':[27476,'176c98742efcfaf7b95ddaf6fd2193df844c607598d4da2ee5d1981f9646fa27'],
  'floor_lantern.webp':[23172,'9f048f38b88e24c543112f0f8dd7d4f603e1287055a6cafeb4d5e9964068375e'],
  'hanging_herbs.webp':[40816,'497f0ed747ae54866767540646ccb0f174f3266c2c9ab188426465488422f697'],
  'nameplate_blank.webp':[15818,'58fa650f31a98ced456b56b3a210aebaed075c104563841fcdda9582e08fa987'],
  'showcase_empty.webp':[22992,'109dc98cfc0ee2b1d67df93422be81f08684043da07e674dd519cfbc10dc763e'],
  'workbench.webp':[63590,'78f12a486345ef943b3da3f4680031c57eb5e28c9d03ebfd8f8858b470d8456a'],
  'workshop_clean.webp':[247338,'cf059f917ed2dad5bc119954a5b1751420b67caf8d1b679c2b3714f7019e495f'],
};
if(readdirSync(dir).sort().join('|')!==Object.keys(manifest).sort().join('|'))throw Error('unexpected workshop 0.9.7 derivative set');
for(const [name,[bytes,sha]] of Object.entries(manifest)){
 const raw=readFileSync(resolve(dir,name));
 if(raw.length!==bytes||createHash('sha256').update(raw).digest('hex')!==sha)throw Error('workshop derivative mismatch: '+name);
}
console.log('8/8 exact owner-approved in-use 0.9.7 workshop WebP');

/* 688 bounded derived animation, source and reserve excluded. */
const hearth=resolve(process.argv[2],'hearth683');
const hearthName='fire-loop.webp',hearthRaw=readFileSync(resolve(hearth,hearthName));
if(readdirSync(hearth).sort().join('|')!==hearthName||
   hearthRaw.length!==88344||
   createHash('sha256').update(hearthRaw).digest('hex')!=='11772150903fc6ddd119b9eae0d01eab6d95048754132c683c169bccbb1328aa')
 throw Error('hearth683 exact derivative mismatch');
console.log('1/1 exact reviewed hearth683 animation WebP');
