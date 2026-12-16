export function audit(room,interactions){
  const xy=p=>p.footAnchor_norm||p.polyPoint||[p.x,p.y];
  function contains(poly,point){
    const [x,y]=point;
    let inside=false;
    for(let i=0,j=poly.length-1;i<poly.length;j=i++){
      const [a,b]=Array.isArray(poly[i])?poly[i]:xy(poly[i]);
      const [c,d]=Array.isArray(poly[j])?poly[j]:xy(poly[j]);
      const cross=(c-a)*(y-b)-(d-b)*(x-a);
      if(Math.abs(cross)<1e-10&&(x-a)*(x-c)<=0&&(y-b)*(y-d)<=0)return true;
      if((b>y)!==(d>y)&&x<(c-a)*(y-b)/(d-b)+a)inside=!inside;
    }
    return inside;
  }
  const walls=room.hard_colliders_norm||room.collision_zones_norm.filter(z=>z.type==="solid");
  const points=[...(room.spawn_points_norm||[]),...(interactions.points||interactions.interaction_points_norm)];
  const failures=[];
  for(const p of points){
    const pt=xy(p);
    if(!pt.every(Number.isFinite))throw Error(p.id);
    const hits=walls.filter(w=>contains(w.poly||w.polygon,pt)).map(w=>w.id);
    if(!contains(room.walkable_floor_polygon_norm,pt))hits.push("outside");
    if(hits.length)failures.push([p.id,...hits]);
  }
  return {tested:points.length,failures};
}
