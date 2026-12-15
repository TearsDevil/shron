// Pure RGBA processing. Never overwrite source pixels.
export function isolate(src,w,h,mode="green"){
  if(!["green","white","alpha"].includes(mode)||!w||!h||src.length!==4*w*h) throw Error("Invalid raster");
  const out=new Uint8ClampedArray(src);
  if(mode==="alpha")return out;
  const bg=new Uint8Array(w*h),queue=new Int32Array(w*h);
  let tail=0;
  function add(i){
    if(bg[i])return;
    const k=i*4,r=src[k],g=src[k+1],b=src[k+2];
    if(mode==="white"?Math.min(r,g,b)>=246:g>183&&Math.max(r,b)<85&&g-Math.max(r,b)>125){
      bg[i]=1;queue[tail++]=i;
    }
  }
  for(let x=0;x<w;x++){add(x);add((h-1)*w+x)}
  for(let y=0;y<h;y++){add(y*w);add(y*w+w-1)}
  if(!tail)throw Error("No keyed boundary");
  for(let p=0;p<tail;p++){
    const i=queue[p],x=i%w;
    if(x)add(i-1);
    if(x<w-1)add(i+1);
    if(i>=w)add(i-w);
    if(i<w*(h-1))add(i+w);
  }
  for(let i=0;i<w*h;i++){
    const k=i*4;
    if(bg[i]){out.fill(0,k,k+4);continue}
    if(mode==="white")continue;
    if(!(i%w&&bg[i-1]||i%w<w-1&&bg[i+1]||bg[i-w]||bg[i+w]))continue;
    const limit=Math.max(src[k],src[k+2]),spill=src[k+1]-limit;
    if(spill>24){
      out[k+1]=limit+6;
      out[k+3]=src[k+3]*(1-Math.min(1,(spill-24)/200));
    }
  }
  return out;
}

// Split only along transparent gutters. Fail closed on a crowded atlas.
export function cells(p,w,h,cols=1,rows=1){
  const X=new Uint32Array(w),Y=new Uint32Array(h);
  for(let i=0;i<w*h;i++)if(p[i*4+3]>32){X[i%w]++;Y[Math.floor(i/w)]++}
  function cuts(hist,count){
    if(!Number.isInteger(count)||count<1||count>hist.length)throw Error("Bad grid");
    const step=hist.length/count, result=[0];
    for(let k=1;k<count;k++){
      let start=-1,len=0,cut=-1;
      for(let x=Math.ceil((k-.28)*step);x<(k+.28)*step;x++){
        if(hist[x]){start=-1;continue}
        if(start<0)start=x;
        if(x-start+1>len){len=x-start+1;cut=Math.floor((start+x)/2)}
      }
      if(len<3)throw Error("No safe gutter for division "+k);
      result.push(cut);
    }
    return result.concat(hist.length);
  }
  const xs=cuts(X,cols),ys=cuts(Y,rows),rects=[];
  for(let r=0;r<rows;r++)for(let c=0;c<cols;c++){
    let l=w,t=h,b=-1,a=-1;
    for(let y=ys[r];y<ys[r+1];y++)for(let x=xs[c];x<xs[c+1];x++){
      if(p[(y*w+x)*4+3]<=32)continue;
      l=Math.min(l,x);t=Math.min(t,y);a=Math.max(a,x);b=Math.max(b,y);
    }
    if(a<0||!l||!t||a===w-1||b===h-1)throw Error("Missing or clipped artwork");
    rects.push({left:l-1,top:t-1,width:a-l+3,height:b-t+3});
  }
  return rects;
}
