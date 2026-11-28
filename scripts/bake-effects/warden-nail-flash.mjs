import {hex} from '../../.local-tools/pixelfx/src/core/index.js';
import {bake} from './warden-forked-slash.mjs';

const output=new URL('../../art/warden/nail-flash/current/',import.meta.url);
const [rim,face,lit,ion,blue]=['#7fbff2','#bce4ff','#edfbff','#52dfff','#397cc6'].map(hex);
// Hand-keyed outer and inner brush edges, following the swing around the Warden.
const side=[
  [[0,0],[29,2],[64,13],[65,23],[65,35],[39,43],[10,44]],
  [[0,0],[22,5],[42,14],[43,22],[44,30],[24,40],[10,44]],
];
const down=[
  [[61,20],[61,45],[47,73],[32,75],[11,80],[-5,42],[9,0]],
  [[61,20],[54,42],[44,56],[32,57],[17,60],[1,30],[9,0]],
];
function point(path,t){
  const i=t<.5?0:3, f=t*2-i/3, g=1-f;
  return [0,1].map(k=>g**3*path[i][k]+3*g*g*f*path[i+1][k]+3*g*f*f*path[i+2][k]+f**3*path[i+3][k]);
}
function paint(p,edges,k){
  if(k<2)return;
  function at(t,z){
    const a=point(edges[0],t), b=point(edges[1],t);
    return a.map((v,i)=>v+(b[i]-v)*z);
  }
  function brush(start,end,depth,width,color){
    const outer=[],inner=[];
    for(let i=0;i<=36;i++){
      const u=i/36,t=start+(end-start)*u;
      outer.push(at(t,depth));
      inner.push(at(t,depth+width*Math.sin(Math.PI*u)**.7));
    }
    p.poly(outer.concat(inner.reverse()),color);
  }
  if(k>=4){
    // Only the exit lip survives: under the side sweep and up the left side of the downcut.
    const from=edges===down?.60:.53;
    brush(from,.99,.14,.37,rim);
    brush(from+.03,.96,.19,.18,face);
    return;
  }
  brush(0,1,0,1.02,rim);
  brush(.015,.995,.045,.87,face);
  brush(.10,.90,.16,.56,lit);
  brush(.07,.38,.93,.20,face);
  // A short return stroke shares its contacts with the painted lip. The first
  // discharge crosses the hollow; the next runs forwards onto the cutting edge.
  const entry=k===2;
  const bolts=entry
    ? [[.20,.60],[.29,.94],[.36,1.34],[.34,1.05],[.48,1.49],[.46,1.15],[.57,.70]]
    : [[.40,.78],[.50,.55],[.48,.69],[.58,.16],[.60,.26],[.65,-.27],[.68,-.10],[.80,.13]];
  const path=bolts.map(([t,z])=>at(t,z));
  const branch=entry
    ? [path[4],at(.43,1.66),at(.40,1.56),at(.35,1.78)]
    : [path[5],at(.59,-.34),at(.61,-.45),at(.55,-.58)];
  const hot=entry?.40:.62;
  brush(hot-.15,hot+.17,.08,.70,face);
  brush(hot-.10,hot+.11,.16,.43,lit);
  p.polyline(path,blue);
  p.polyline(branch,ion);
  p.polyline(path.slice(3,6),lit);
  for(let i=1;i<path.length;i++) p.glowLine(...path[i-1],...path[i],3,ion,.22);
  // Alternate the electrodes between lips. Each filament is a single logical
  // pixel; the glow is concentrated at the kink and never widens the stroke.
  const filaments=entry
    ? [[.12,.14,.18,-.76],[.29,.18,.08,-.49],[.50,.17,.18,-.46],
       [.66,.16,.78,.54],[.78,.13,.15,-.83],[.29,.17,.42,.22]]
    : [[.16,.18,.88,.80],[.32,.16,.08,-.58],[.41,.13,.70,.55],
       [.56,.14,.66,.54],[.74,.17,.76,.84],[.22,.14,.38,-.26]];
  for(const [start,span,lip,lift] of filaments) {
    const tip=(u,h)=>at(start+span*u,lip+lift*h);
    const wire=[tip(0,0),tip(.34,.74),tip(.29,.37),tip(.71,1),tip(.65,.55),tip(1,0)];
    p.polyline(wire,lift>0?blue:ion);
    p.line(...wire[2],...wire[3],lift>0?ion:lit);
    p.glowLine(...wire[2],...wire[3],2.8,ion,.25);
  }
}
for(const motion of ['ground','air','down']){
  bake(motion==='down'?'downcut':'sidecut',(p,shape,k)=>paint(p,motion==='down'?down:side,k),
    motion,[0,1,2,3,4,5,6],output,(frame,k)=>{
      if(k<4)return;
      const opacity=k===4?.72:.36;
      for(let i=0;i<frame.color.length;i++){
        const c=frame.color[i];
        frame.color[i]=(c&0xffffff)|(Math.round((c>>>24)*opacity)<<24);
      }
    });
}
