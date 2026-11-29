// pixelfx의 midpoint-displacement 방전 알고리즘을 검광 공간에 투영한다.
// stroke/zigzag: Sprite Fusion lightning, MIT, Copyright (c) 2026 Hugo Duprez.
import { fit, Rng, createFrame, painterFor } from '../../../.local-tools/pixelfx/src/core/index.js';
import { zigzag, stroke } from '../../../.local-tools/pixelfx/src/fx/lightning/_lib.js';
export const meta={name:'Arc cleave',desc:'검광 전체를 이루는 순간 분기 방전',tags:['slash','electric'],size:[256,224],origin:[96,110],fps:40,duration:.15,loop:false,bg:'dark',options:{seed:83,kind:'ground',draft:'a',palette:['#101d4b','#143579','#1c56ba','#237fe4','#45bfff','#8cdeff','#d3f6ff','#f5ffff']}};
const locate=(u,v,kind)=>{
  u=Math.max(0,Math.min(1,u));v=Math.max(0,Math.min(1,v));
  let x=-54+124*Math.sin(Math.PI*u)+24*u-45*Math.pow(Math.sin(Math.PI*u),.85)*v;
  let y=-46*Math.cos(Math.PI*u);
  if(kind==='down') [x,y]=[-y*1.32,x*1.13-18];
  if(kind==='air') [x,y]=[x*.99+y*.14,-x*.14+y*.99];
  return [x,y];
};
function paint(p,t,o){
  if(t<0||t>=.15)return;
  const f=Math.floor(t*40+1e-5),power=[.7,1,.86,.52,.24,.07][f];
  const C=fit(o.palette,8),r=new Rng(o.seed+f*71);
  // 방전·검광의 수명이 같고 윤곽은 프레임에 관계없이 고정된다.
  // 색 띠를 만들지 않는 얕은 전리층.
  const translucent=new Proxy(p,{get(target,key){
    if(key==='px')return (x,y,c)=>target.blend(x,y,c,power);
    if(key==='dot')return (x,y,c,a)=>target.blend(x,y,c,a*power);
    const v=target[key];return typeof v==='function'?v.bind(target):v;
  }});
  const body=new Proxy(p,{get(target,key){
    if(key==='put')return (x,y,c)=>target.blendPx(x,y,c,.68*power);
    const v=target[key];return typeof v==='function'?v.bind(body):v;
  }});
  for(let i=0;i<36;i++){const u=i/36,v=(i+1)/36;body.poly([locate(u,0,o.kind),locate(v,0,o.kind),locate(v,1,o.kind),locate(u,1,o.kind)],C[3]);}
  const count=o.draft==='a'?8:o.draft==='b'?5:7;
  for(let j=0;j<count;j++){
    const start=o.draft==='c'?r.range(0,.55):0;
    const end=o.draft==='c'?Math.min(1,start+r.range(.28,.6)):1;
    const level=(j+.5)/count;
    const bolt=zigzag(r,start*200,level*34,end*200,(o.draft!=='b'?r.range(.05,.95):level)*34,o.draft==='b'?.045:.03,o.draft==='a'?.65:.3,1);
    const paths=bolt.paths.map(q=>({w:q.w,pts:q.pts.map(([x,y])=>locate(x/200,y/34,o.kind))}));
    stroke(translucent,{paths},.9,C,o.draft==='c'?1.6:o.draft==='b'?1.6:1.5,{light:.045*power,core:o.draft==='c'?.85:o.draft==='b'?1.1:.45});
  }
}
// 정해진 40fps 프레임을 캐시한다. 색과 가산광을 분리해 재사용한다.
const cache=new Map();
export function draw(p,t,o){
 if(t<0||t>=meta.duration)return;
 const f=Math.floor(t*40+1e-5),key=JSON.stringify([f,o.kind,o.draft,o.seed,o.palette]);
 let pixels=cache.get(key);
 if(!pixels){
  const frame=createFrame(256,224),brush=painterFor(frame).place(96,110);
  paint(brush,f/40,o);pixels=[];
  for(let i=0;i<frame.color.length;i++){
   const c=frame.color[i],l=frame.light[i]&0xffffff;
   if(c||l)pixels.push([i%256-96,Math.floor(i/256)-110,c,l]);
  }
  cache.set(key,pixels);
 }
 for(const [x,y,c,l] of pixels){if(c)p.blend(x,y,c,(c>>>24)/255);if(l)p.light(x,y,l|0xff000000,1);}
}
export function create(o){
 // 150ms 시퀀스는 준비 단계에서 한 번 생성하고 재생 중에는 픽셀만 합성한다.
 const prepared=painterFor(createFrame(256,224)).place(96,110);
 for(let f=0;f<6;f++)draw(prepared,f/40,o);
 let t=0;
 return {update(dt){t+=dt;},draw(p){draw(p,t,o);}};
}
