// The filled sweep is drawn first. Its own edge supplies both contacts of every spark.
import {hex} from '../../.local-tools/pixelfx/src/core/index.js';
import {bake, stroke} from './warden-forked-slash.mjs';

const output = new URL('../../art/warden/crescent-studies/',import.meta.url);
const [dusk, teal, jade, frost, milk, lilac] =
  ['#727fc0','#55b3c6','#91e1df','#c9f6f0','#f2fff9','#c0c9ed'].map(hex);
const [channel, ion, core] = ['#3654af','#1bcfe9','#befffa'].map(hex);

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
function spark(p,at,k,t,span,depth,height) {
  const start=t+.035*(k-4);
  const envelope=[.85,1,.90][k-3];
  const offset=height*envelope;
  function point(u,h) {
    const s=start+span*u;
    const edge=at(s,depth), outer=at(s,0), inner=at(s,1);
    const dx=outer[0]-inner[0], dy=outer[1]-inner[1];
    const d=Math.hypot(dx,dy)||1;
    return [edge[0]+dx/d*h,edge[1]+dy/d*h];
  }
  // Break away from the face and reattach. A deep-blue sleeve stays legible
  // over the white blade while the cyan filament reads over the background.
  const jog=k%2 ? .30 : .43;
  const line=[point(0,0),point(.17,offset*.23),point(.38,offset*.85),
              point(.34,offset*jog),point(.72,offset),point(.69,offset*.47),point(1,0)];
  const fork=[line[2],point(.24,offset*1.10),point(.19,offset*.90),point(.04,offset*1.42)];
  stroke(p,line,1.65,channel);
  p.polyline(fork,ion);
  p.polyline(line,ion);
  p.polyline(line.slice(k%2 ? 1 : 3,k%2 ? 4 : 6),core);
  p.line(...line[4],...line[5],milk);
  p.glowLine(...line[3],...line[4],3,ion,.28);
}

// A streamer jumps from a second contact, forks, and strikes the opposite lip.
// Keep its core one pixel wide so the blade face remains visible through the gap.
function streamer(p,at,start,end,depth,lift) {
  const point=(t,d)=>at(start+(end-start)*t,depth+d*lift);
  const path=[point(0,0),point(.28,.33),point(.44,.91),point(.41,.40),
              point(.72,1),point(.82,.47),point(1,0)];
  stroke(p,path,1.25,channel);
  p.polyline(path,ion);
  p.polyline(path.slice(2,5),core);
  const twig=[path[4],point(.78,1.29),point(.84,1.13),point(.96,1.48)];
  p.polyline(twig,ion);
  p.glowLine(...path[1],...path[2],3,ion,.32);
  p.glowLine(...path[4],...path[5],3,ion,.38);
  p.glow(...path.at(-1),3.5,ion,.40);
}

// The return stroke progresses along the edge within the three blade frames.
function discharge(p,at,k,start,span,depth,height) {
  spark(p,at,k,start,span,depth,height);
  const polarity=Math.sign(height);
  const farLip=polarity>0 ? .93 : .06;
  const shift=.04*(k-4);
  streamer(p,at,.48+shift,.84+shift,farLip,polarity*.66);
  if(k===4) streamer(p,at,.10,.35,depth,-polarity*.51);
}

// Broad white enamel, with a short surface discharge at its shoulder.
function ivory(p,at,k) {
  leaf(p,at,0,1,0,1.13,jade);
  leaf(p,at,.01,.98,.035,.91,milk);
  discharge(p,at,k,.24,.48,.08,12);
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
  discharge(p,at,k,.27,.42,.90,-13);
}

// A long bevel and a triangular reflected plane. A hairline jumps the facet corner.
function bevel(p,at,k) {
  leaf(p,at,0,1,.04,1.05,lilac);
  band(p,at,0,1,()=>0,u=>.69*swell(u),frost);
  p.poly([[.28,.12],[.47,-.11],[.62,.025],[.49,.36]].map(([t,d])=>at(t,d)),jade);
  p.poly([[.15,.10],[.48,.03],[.68,.18],[.43,.50]].map(([t,d])=>at(t,d)),milk);
  p.poly([[.44,.61],[.60,.39],[.78,.27],[.67,.52]].map(([t,d])=>at(t,d)),dusk);
  discharge(p,at,k,.33,.41,.55,17);
}

// The reflected edge lags a narrow main blade, then rejoins it near the tip.
function echo(p,at,k) {
  const lag=k<4?.36:k<6?.15:.07;
  leaf(p,at,.08,.94,.53+lag,.49,teal);
  leaf(p,at,.19,.90,.60+lag,.24,frost);
  leaf(p,at,0,1,-.06,.73,milk);
  discharge(p,at,k,.32,.43,.50,-17);
}

// A wide, cool inner face reflects one travelling patch of white light.
function tide(p,at,k) {
  leaf(p,at,0,1,0,1.17,jade);
  band(p,at,.02,.99,()=>.02,u=>.32*swell(u),milk);
  const focus=.31+.045*Math.min(k,6);
  band(p,at,focus-.20,focus+.22,u=>.24+.19*u,u=>.24+.19*u+.42*swell(u),frost);
  leaf(p,at,.18,.81,.88,.28,teal);
  band(p,at,.38,.82,u=>1.01+.18*swell(u),u=>1.01+.36*swell(u),jade);
  discharge(p,at,k,focus-.17,.40,.81,-14);
}

const phases=[
  null,null,null,[0,.80,.83],[0,1,1],[.17,1,.68],[.55,.98,.31],
  [.65,.96,.20],null,null,null,null,
];
for (const [name,draw] of Object.entries({ivory,quill,bevel,echo,tide})) {
  for(const motion of ['ground','air','down']) {
    bake(name,(p,shape,k)=>{
      if(k>=8) return;
      if(k<3) {
        const [x,y]=shape.leader[0], [tx,ty]=shape.leader.at(-1);
        const f=k===1?.33:.78;
        p.poly([[x,y],[x+(tx-x)*f,y+(ty-y)*f],[x+(tx-x)*f*.47,y+(ty-y)*f*.47+1.25]],k===1?teal:frost);
        return;
      }
      const at=surface(motion==='down'?down:side,...phases[k]);
      if(k<6) draw(p,at,k);
      else {
        // The reference's last mark occupies only the exit lip of the sweep.
        leaf(p,at,0,1,.19,.87,k===6?jade:teal);
        leaf(p,at,.20,.84,.29,.32,frost);
        if(k===6) p.glowLine(...at(.46,.35),...at(.68,.35),2,jade,.12);
      }
    },motion,phases.map((_,i)=>i),output,(frame,k)=>{
      if(k!==6 && k!==7) return;
      const opacity=k===6 ? .72 : .31;
      for(let i=0;i<frame.color.length;i++) {
        const c=frame.color[i];
        frame.color[i]=(c&0xffffff)|(Math.round((c>>>24)*opacity)<<24);
      }
    });
  }
}
