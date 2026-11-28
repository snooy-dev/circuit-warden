// The filled sweep is drawn first. Its own edge supplies both contacts of every spark.
import {hex} from '../../.local-tools/pixelfx/src/core/index.js';
import {afterglow} from './warden-afterglow.mjs';
import {bake} from './warden-forked-slash.mjs';

const output = new URL('../../art/warden/crescent-studies/',import.meta.url);
const [dusk, teal, jade, frost, milk, lilac] =
  ['#727fc0','#55b3c6','#91e1df','#c9f6f0','#f2fff9','#c0c9ed'].map(hex);

// Two joined cubics along each lip. The lower stroke runs from right to left.
const side = {
  outer:[[0,0],[26,1],[63,11],[66,22],[69,33],[43,43],[10,44]],
  inner:[[0,0],[19,5],[44,14],[44,22],[44,30],[23,40],[10,44]],
};
const down = {
  outer:[[61,21],[62,41],[50,72],[31,75],[10,82],[-6,37],[9,0]],
  inner:[[61,21],[56,40],[43,56],[31,56],[16,58],[3,26],[9,0]],
};
function cubic(points,t) {
  const i=t<.5 ? 0 : 3;
  const f=i===0 ? t*2 : t*2-1, g=1-f;
  return [0,1].map(axis=>points[i][axis]*g**3+3*points[i+1][axis]*g*g*f
                        +3*points[i+2][axis]*g*f*f+points[i+3][axis]*f**3);
}
const clamp=t=>Math.max(0,Math.min(1,t));
const swell=t=>Math.sin(Math.PI*clamp(t));

// Depth is measured from the outer edge toward the hollow of the crescent.
function surface(path,start,end,width) {
  return (u,depth) => {
    const t=start+(end-start)*u, a=cubic(path.outer,t), b=cubic(path.inner,t);
    const d=.12+(depth-.12)*width;
    return [a[0]+(b[0]-a[0])*d,a[1]+(b[1]-a[1])*d];
  };
}
function band(p,at,a,b,lo,hi,color) {
  const top=[], bottom=[];
  for (let i=0;i<=36;i++) {
    const u=i/36, t=a+(b-a)*u;
    top.push(at(t,lo(u))); bottom.push(at(t,hi(u)));
  }
  p.poly(top.concat(bottom.reverse()),color);
}
function leaf(p,at,a,b,edge,thickness,color) {
  band(p,at,a,b,()=>edge,u=>edge+thickness*swell(u)**.62,color);
}
function spark(p,at,t,depth,reach,tint) {
  const line=[[t,depth],[t+.032,depth-reach*.68],[t+.046,depth-reach*.41],
              [t+.065,depth-reach],[t+.116,depth]].map(([u,d])=>at(u,d));
  p.polyline(line,tint);
  p.line(...line[2],...at(t+.048,depth-reach*1.15),jade);
  p.line(...line[2],...line[3],milk);
  p.glowLine(...line[2],...line[3],2,jade,.18);
}

// Broad white enamel, with a short surface discharge at its shoulder.
function ivory(p,at,k) {
  leaf(p,at,0,1,0,1.13,jade);
  leaf(p,at,.01,.98,.035,.91,milk);
  if(k===4 || k===5) spark(p,at,k===4?.43:.59,.045,.31,frost);
}

// A single belly combs into brush tips. Charge bridges a notch in the brush.
function quill(p,at,k) {
  leaf(p,at,0,.98,-.035,.77,frost);
  leaf(p,at,.12,1,.28,.65,milk);
  leaf(p,at,.23,.85,.72,.33,jade);
  leaf(p,at,.07,.36,.97,.24,frost);
  leaf(p,at,.29,.60,1,.27,milk);
  // Pull two fine bristles inward from the same wet belly of the stroke.
  band(p,at,.10,.48,u=>1.55-.75*u,u=>1.55-.75*u+.16*swell(u),frost);
  band(p,at,.20,.50,u=>1.62-.64*u,u=>1.62-.64*u+.11*swell(u),jade);
  if(k===3 || k===4) spark(p,at,.32,.94,-.36,teal);
}

// A long bevel and a triangular reflected plane. A hairline jumps the facet corner.
function bevel(p,at,k) {
  leaf(p,at,0,1,.04,1.05,lilac);
  band(p,at,0,1,()=>0,u=>.69*swell(u),frost);
  p.poly([[.28,.12],[.47,-.11],[.62,.025],[.49,.36]].map(([t,d])=>at(t,d)),jade);
  p.poly([[.15,.10],[.48,.03],[.68,.18],[.43,.50]].map(([t,d])=>at(t,d)),milk);
  p.poly([[.44,.61],[.60,.39],[.78,.27],[.67,.52]].map(([t,d])=>at(t,d)),dusk);
  if(k===4 || k===5) spark(p,at,.57,.39,-.29,jade);
}

// The reflected edge lags a narrow main blade, then rejoins it near the tip.
function echo(p,at,k) {
  const lag=k<4?.36:k<6?.15:.07;
  leaf(p,at,.08,.94,.53+lag,.49,teal);
  leaf(p,at,.19,.90,.60+lag,.24,frost);
  leaf(p,at,0,1,-.06,.73,milk);
  if(k===4 || k===5) spark(p,at,.46,.54,-.32,teal);
}

// A wide, cool inner face reflects one travelling patch of white light.
function tide(p,at,k) {
  leaf(p,at,0,1,0,1.17,jade);
  band(p,at,.02,.99,()=>.02,u=>.32*swell(u),milk);
  const focus=.31+.045*Math.min(k,6);
  band(p,at,focus-.20,focus+.22,u=>.24+.19*u,u=>.24+.19*u+.42*swell(u),frost);
  leaf(p,at,.18,.81,.88,.28,teal);
  band(p,at,.38,.82,u=>1.01+.18*swell(u),u=>1.01+.36*swell(u),jade);
  if(k===4 || k===6) spark(p,at,focus,.76,-.37,frost);
}

const phases=[
  null,null,null,[0,.80,.83],[0,1,1],[.15,1,.79],[.43,.99,.47],
  [.62,.98,.24],[.77,.95,.09],null,null,null,
];
for (const [name,draw] of Object.entries({ivory,quill,bevel,echo,tide})) {
  for(const motion of ['ground','air','down']) {
    bake(name,(p,shape,k)=>{
      if(k>=9) return;
      if(k<3) {
        const [x,y]=shape.leader[0], [tx,ty]=shape.leader.at(-1);
        const f=k===1?.33:.78;
        p.poly([[x,y],[x+(tx-x)*f,y+(ty-y)*f],[x+(tx-x)*f*.47,y+(ty-y)*f*.47+1.25]],k===1?teal:frost);
        return;
      }
      const at=surface(motion==='down'?down:side,...phases[k]);
      draw(p,at,k);
    },motion,phases.map((_,i)=>i),output,afterglow(.46,.045));
  }
}
