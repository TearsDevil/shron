// Run with the two extracted V2 collision maps, D3 first then D4.
import {readFileSync} from "node:fs";
import {audit} from "./geometry.mjs";
const nav=readFileSync(new URL("../../backend/app/domains/world/navigation_030.py",import.meta.url),"utf8");
const parts=nav.split(/DEFAULT_(?:IZBA|CELLAR_1)_NAVMESH = RoomNavMesh/).slice(1);
if(parts.length!==2)throw Error("Navigation format changed");
const reports={};
for(const [i,part] of parts.entries()){
  const nodes=Object.fromEntries([...part.matchAll(/"(wp_\w+)": \(([\d.]+), ([\d.]+)\)/g)].map(([,id,x,y])=>[id,[+x,+y]]));
  const pairs=[...part.matchAll(/\("(wp_\w+)", "(wp_\w+)"\)/g)].map(([,a,b])=>[a,b]);
  if(!pairs.length||!Object.keys(nodes).length)throw Error("Empty navigation");
  const room=JSON.parse(readFileSync(process.argv[2+i],"utf8"));
  room.spawn_points_norm=[];
  const points=Object.entries(nodes).map(([id,[x,y]])=>({id,x:x/540,y:y/960}));
  const routes=pairs.map(([a,b])=>{
    const [x,y]=nodes[a],[u,v]=nodes[b],n=Math.ceil(Math.hypot(u-x,v-y));
    const sample=Array.from({length:n+1},(_,k)=>({id:k,x:(x+(u-x)*k/n)/540,y:(y+(v-y)*k/n)/960}));
    const hits=audit(room,{points:sample}).failures;
    return [a,b,hits.length,[...new Set(hits.flatMap(z=>z.slice(1)))]];
  });
  reports[i?"D4":"D3"]={anchors:audit(room,{points}),routes};
}
console.log(JSON.stringify(reports,null,2));
