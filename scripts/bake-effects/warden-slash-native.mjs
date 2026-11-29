// New curve-based renderer. No image deformation or earlier candidate geometry.
// Palette, echo and electric inking reference: approved sword-trail-electric-v4.
// Sprite Fusion slash/lightning, MIT, Copyright (c) 2026 Hugo Duprez.
import {mkdirSync,writeFileSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import {createFrame,painterFor,composite,hex,Rng} from '../../.local-tools/pixelfx/src/core/index.js';
import {encodePNG} from '../../.local-tools/pixelfx/tools/lib/png.mjs';

export const meta={name:'Warden native curved electric slash',desc:'Analytic crescent and inner echo with v4 current heads and compact forks.',tags:['electric','slash','directional'],size:[480,448],origin:[0,0],duration:.15,fps:40,loop:false,bg:'dark',options:{motion:'ground',seed:7}};
const C=['#071657','#0034a5','#005fe5','#00b5f5','#4cddff','#c3f7ff','#ffffff'].map(hex);
const OUT=new URL('../../art/warden/electric-energy-slash/native-v4/',import.meta.url);
const curves={
  ground:[[[251,181],[330,181],[384,198],[384,231]],[[384,231],[384,267],[330,274],[274,274]]],
  'ground-tail':[[[374,243],[360,256],[342,264],[326,264]],[[326,264],[308,268],[291,267],[281,263]]],
  'down-tail':[[[227,337],[209,320],[198,302],[198,284]],[[198,284],[197,263],[204,243],[216,233]]],
  down:[[[312,281],[317,335],[285,376],[258,376]],[[258,376],[205,376],[177,306],[216,234]]],
};
const clamp=x=>Math.max(0,Math.min(1,x));
function point(motion,u,inward=0){
  const base=motion.replace('air','ground'),segments=curves[base];
  const k=u<.5?0:1,t=clamp(u*2-k),v=1-t,[a,b,c,d]=segments[k];
  let x=v*v*v*a[0]+3*v*v*t*b[0]+3*v*t*t*c[0]+t*t*t*d[0];
  let y=v*v*v*a[1]+3*v*v*t*b[1]+3*v*t*t*c[1]+t*t*t*d[1];
  const dx=3*v*v*(b[0]-a[0])+6*v*t*(c[0]-b[0])+3*t*t*(d[0]-c[0]);
  const dy=3*v*v*(b[1]-a[1])+6*v*t*(c[1]-b[1])+3*t*t*(d[1]-c[1]);
  const length=Math.hypot(dx,dy)||1;
  // The curve and its analytic normal are shared by all material and electrical layers.
  if(!motion.endsWith('-tail')){
    const down=motion==='down';
    x=down?x:320+(x-320)*.92;
    y=down?y:228+(y-228)*.82;
    if(inward>0){
      const inner=down?
        [[[312,281],[283,311],[278,338],[258,338]],[[258,346],[235,346],[212,290],[216,234]]]:
        [[[256.5,189.5],[290,205],[332,216],[332,230]],[[332,230],[332,245],[306,253],[277.7,265.7]]];
      const [ia,ib,ic,id]=inner[k];
      const ix=v*v*v*ia[0]+3*v*v*t*ib[0]+3*v*t*t*ic[0]+t*t*t*id[0];
      const iy=v*v*v*ia[1]+3*v*v*t*ib[1]+3*v*t*t*ic[1]+t*t*t*id[1];
      const q=inward/Math.max(.01,26*envelope(u));
      x+=(ix-x)*q;y+=(iy-y)*q;
    }else{x-=dy/length*inward;y+=dx/length*inward;}
  }else{x-=dy/length*inward;y+=dx/length*inward;}
  if(motion.startsWith('air')){x+=7;y-=3;}
  return [x,y];
}
function envelope(u){return Math.pow(Math.max(0,Math.sin(Math.PI*u)),.9)*(.55+.75*u);}
function ribbon(p,motion,start,end,width,offset,fade,echo=false){
  const bands=echo?[[0,.25,5],[.25,.55,3],[.55,1,1]]:[[0,.20,6],[.20,.37,5],[.37,.61,4],[.61,.82,3],[.82,1,2]];
  const steps=150;
  for(let i=0;i<steps;i++){
    const u=start+(end-start)*i/steps,v=start+(end-start)*(i+1)/steps;
    const spread=t=>envelope(motion.endsWith('-tail')&&!motion.startsWith('down')?Math.pow(t,.55):t);
    const w=width*spread(u),z=width*spread(v),o=offset*spread(u),o2=offset*spread(v);
    for(const [lo,hi,c] of bands)p.poly([point(motion,u,o+w*lo),point(motion,v,o2+z*lo),point(motion,v,o2+z*hi),point(motion,u,o+w*hi)],C[c],fade);
  }
}
function ink(p,pts,power,thin=false){
  for(let i=1;i<pts.length;i++){
    const a=pts[i-1],b=pts[i];
    if(!thin)p.beam(...a,...b,1.8,C[1]);
    p.line(a[0]+1,a[1],b[0]+1,b[1],C[3]);
    p.line(...a,...b,C[power>.6?6:power>.3?5:3]);
    if(i%3===0)p.glow(...b,3,C[4],.26*power);
  }
}
export function draw(p,time,o){
  const f=Math.floor(time*40+1e-6);if(f<2||f>5)return;
  const residual=f>=4,power=[0,0,1,1,.62,.28][f],start=0,end=1;
  const width=residual?(o.motion==='down'?25:14):26;
  o={...o,motion:o.motion+(residual?'-tail':'')};
  if(o.layer!=='discharge'){
    ribbon(p,o.motion,start,end,residual?2:5,residual?11:26,(residual?.5:power*.8),true);
    ribbon(p,o.motion,start,end,width,0,1);
    for(const u of [.35,.6,.82])if(u>=start)p.glow(...point(o.motion,u,8),10,C[3],.08*power);
  }
  if(o.layer==='body')return;
  const r=new Rng((o.seed??7)+f*139),head=f===2?.76:f===3?.92:.98;
  for(let j=0;j<(residual?1:2);j++){
    const stop=head-j*.26,begin=Math.max(start+.02,stop-(j?.14:.24)*power);
    if(begin>=stop)continue;
    const pts=[],n=Math.max(3,Math.ceil((stop-begin)*60));
    for(let k=0;k<=n;k++){const u=begin+(stop-begin)*k/n;pts.push(point(o.motion,u,(j?17:7)*envelope(u)+r.range(-2,2)));}
    ink(p,pts,power);
    const m=Math.floor(n*.6),u=begin+(stop-begin)*m/n;
    ink(p,[pts[m],point(o.motion,u+.015,20*envelope(u)),point(o.motion,u+.045,26*envelope(u)),point(o.motion,u+.025,30*envelope(u))],power*.8,true);
  }
  for(let j=0;j<(residual?1:3);j++){
    const u=head-.08-j*.23,reach=(5+r.range(0,5))*power;
    const pts=[point(o.motion,u,1),point(o.motion,u-.012,-reach*.45),point(o.motion,u+.018,-reach*.65),point(o.motion,u+.004,-reach)];
    ink(p,pts,power,true);
    if(j===0&&f%2===0)ink(p,[pts[2],point(o.motion,u+.04,-reach*.8),point(o.motion,u+.06,-reach*.95)],power*.8,true);
  }
}
export function bake(){
  mkdirSync(OUT,{recursive:true});
  for(const motion of ['ground','air','down'])for(const layer of ['combined','discharge','body']){
    const sheet=new Uint8Array(6144*448*4);
    for(let i=0;i<12;i++){
      const frame=createFrame(512,448),pixels=new Uint8Array(512*448*4);
      draw(painterFor(frame),i/40,{motion,seed:7,layer});composite(frame,pixels,null);
      for(let y=0;y<448;y++)sheet.set(pixels.subarray(y*512*4,(y+1)*512*4),(y*6144+i*512)*4);
    }
    writeFileSync(new URL(motion+(layer==='combined'?'':'-'+layer)+'.png',OUT),encodePNG(6144,448,sheet));
  }
}
if(process.argv[1]===fileURLToPath(import.meta.url))bake();
