// Frame space 116 × 155. The sole ends at y=154. At most one foot swings.
export function leg(distance, side, horizontal=1) {
  const phase=(distance/88+(side===1 ? .5:0))%1;
  const t=phase*2;
  const swing=t>1;
  const lift=swing?Math.sin((t-1)*Math.PI)**2:0;
  const shift=swing? -22+44*(t-1)-44/Math.PI*Math.sin(2*Math.PI*(t-1)):22-44*t;
  const x=side*10+shift*horizontal;
  const y=145-10*lift;
  const hip=87+1.3*Math.sin(phase*4*Math.PI);
  const dx=x-side*10,dy=y-hip;
  const length=Math.hypot(dx,dy);
  // Equal 32 px links. Project knee depth onto the three-quarter view.
  const bend=Math.sqrt(Math.max(0,32**2-length**2/4))*(.32+.58*lift);
  return {x,y,hip,kx:side*10+dx/2+bend*dy/length,ky:hip+dy/2-bend*dx/length,swing};
}
