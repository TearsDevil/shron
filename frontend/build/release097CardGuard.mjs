import {readFileSync,readdirSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {join} from 'node:path';
const root=join(process.argv[2]||'public/assets','card097');
const expected={
  "band.webp": "7634a3cfa801324b2a31e6354b236914f9dfe904a83066dd69ae2c1e779a7e05",
  "ward.webp": "1b47d6055752ff5e7cf7f913d0a44819a613f4c9dbe1767ccea67e7d10a3d0ec",
  "stab.webp": "7a8072bce9141f255088dd82a12ce8e7512a12df61e77cceffa69e58e3ce221b",
  "oak.webp": "53257afcdf9ac3a589fe0a9f24214151c56dfba020db9608612ed5a41a5c8a25",
  "duck.webp": "e3a4542d057666c02974f64bb45196a7f1bd906c3f19850491eb91d1623acf3b",
  "jab.webp": "16d2f22a49b63d6a64929b99f6c5d2ca843673b80ee39323b31df57240cebcc7",
  "c454_001.webp": "166261c9706f5c6890916c39f2f3410084c34c6e6496675fad9d515c11a7dc61",
  "c454_002.webp": "cd8bbc2ab791fa399d3c83829de12a3b9f46439f87a152eafe05a04f12bf409c",
  "c454_003.webp": "10cd5cbc707cb2f541d8d8f04386d912bd908e816f01614c15973091c087eb23",
  "c454_038.webp": "b4786fe02979b2fe8aba96a7b3b656609904bb1ab37ed1f25574b4c2ea038589",
  "c454_053.webp": "9e9074ead1977aa8b854b526780edcf89f502fa2acb21fa65d0b383e75872687",
  "c454_081.webp": "814b6df0365ce95748b1f481ec19cb64fbf3d63cc36e433c07cc83f7b928aa35",
  "c454_101.webp": "8996a22a1ca99f8631337830de098df4d09ea965b7714029f7d89299ff3e52df",
  "heal_wisps_687.webp": "462edda6bb7cede692a486bf2212ed29b2ddb261c279452633aa19abe38d3f5d",
  "c454_022.webp": "2b1b9d497ada73aa1ceebeef824a752af39f1c8a012e06bd6714eb1bbb275733",
  "c454_031.webp": "f5d6aa247bc04b81c426c6106d4634d82bc6cd04a2d8d9da4fdf1643139e6611",
  "c454_103.webp": "80acbd62e758cadf089b27f345f200eedc39c5f51231ddd0cc0ac6e093efca6b"
};
const actual=readdirSync(root).sort();
if(JSON.stringify(actual)!==JSON.stringify(Object.keys(expected).sort()))throw Error('Card image allowlist mismatch');
for(const file of actual)if(createHash('sha256').update(readFileSync(join(root,file))).digest('hex')!==expected[file])throw Error('Card image SHA256 mismatch: '+file);
console.log('Verified exact card derivatives: '+actual.length);
