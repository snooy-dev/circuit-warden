import {hex} from '../../.local-tools/pixelfx/src/core/index.js';
import {bake} from './warden-forked-slash.mjs';

const output=new URL('../../art/warden/nail-flash/',import.meta.url);
const [rim,face,lit,filament]=['#7fbff2','#bce4ff','#edfbff','#91d8ff'].map(hex);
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
  const t=k===2?.33:.55;
  const pulse=[[t,.70],[t+.06,.51],[t+.05,.65],[t+.15,.32],[t+.19,.33]];
  const pts=pulse.map(([u,z])=>at(u,z));
  p.polyline(pts,filament);
  p.line(...pts[2],...pts[3],lit);
  p.glowLine(...pts[2],...pts[3],4,face,.24);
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
