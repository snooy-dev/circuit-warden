// Lightning subdivision and inking adapted from Sprite Fusion's open-source lightning.
// MIT License, Copyright (c) 2026 Hugo Duprez, https://www.spritefusion.com/pixel-art-vfx/lightning
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { createFrame, painterFor, composite, hex, Rng } from '../../.local-tools/pixelfx/src/core/index.js';
import { stroke, zigzag } from '../../.local-tools/pixelfx/src/fx/lightning/_lib.js';
import { encodePNG } from '../../.local-tools/pixelfx/tools/lib/png.mjs';

const root = new URL('../../art/warden/electric-energy-slash/',import.meta.url);
const output = new URL('trailing-current/',root);
const styles = ['edge','flash','flow','storm'];
const materials = JSON.parse(readFileSync(new URL('source-frames.json',root)));
const clamp = x => Math.max(0,Math.min(1,x));
const C = ['#00163d','#003877','#007bd6','#00bce7','#00e1f3','#79ffff','#d7ffff','#ffffff'].map(hex);
const dischargeColors = [
  ['#1246a8','#1684f5','#53b2ff','#309dff'],
  ['#0065af','#00bce8','#59eeff','#30e5ff'],
  ['#263bad','#425ee5','#8da9ff','#657fff'],
].map(colors=>{const ramp=[...C];[2,4,5,7].forEach((slot,i)=>ramp[slot]=hex(colors[i]));return ramp;});
// The effect fits 480px; bake() pads the right edge to the project's 512px cell.
export const meta = { name:'Warden electric energy slash',size:[480,448],origin:[0,0],
  duration:.30,loop:false,fps:40,bg:'dark',tags:['electric','melee','directional'],
  desc:'A branching current blade: angular blue channels merge into a cyan cutting edge along the reference sweep.',
  options:{motion:'ground',seed:31} };

const shapes={};
function makeShape(pixels) {
  if(!pixels.length) return null;
  const buckets=Array.from({length:48},()=>[]);
  for(const p of pixels) if(p[2]>90) buckets[Math.min(47,Math.floor(p[3]*48))].push(p);
  const edges=buckets.map((bucket,i)=>{
    const group=[...buckets[Math.max(0,i-1)],...bucket,...buckets[Math.min(47,i+1)]];
    group.sort((a,b)=>a[4]-b[4]);
    return group.length ? {low:group[0][4],high:group.at(-1)[4],edge:group[Math.floor((group.length-1)*.9)],samples:group} : null;
  });
  return {pixels,edges};
}
// The source supplies the sweep envelope; electrical channels define the visible blade.
for(const [motion,frames] of Object.entries(materials)) shapes[motion]=frames.map(makeShape);
const zig = t => 1-4*Math.abs(Math.round(t)-t);
// Uneven junctions replace periodic waves; forks return to the same parent current.
const knots=[[0,.61],[.11,.73],[.23,.64],[.29,.82],[.43,.69],[.56,.76],[.64,.59],[.78,.79],[.87,.68],[1,.72]];
function trunk(u) {
  for(let i=1;i<knots.length;i++) if(u<=knots[i][0]) {
    const [a,x]=knots[i-1],[b,y]=knots[i];return x+(y-x)*clamp((u-a)/(b-a));
  }
  return knots.at(-1)[1];
}
function split(u,a,b,depth) {
  if(u<=a || u>=b) return 0;
  const t=(u-a)/(b-a);
  const shape=t<.26?t/.26:t<.43?1-(t-.26)*2.1:t<.66?.643+(t-.43)*1.05:(1-t)/.34*.8845;
  return depth*shape;
}
function channels(u,stage) {
  const v=clamp(u-stage*.009),main=trunk(v);
  return [main,main-split(v,.12,.58,.47)-split(v,.65,.95,.36),
          main-split(v,.29,.76,.60)];
}

function surfacePoint(shape,u,lane) {
  let i=Math.max(0,Math.min(47,Math.round(u*47)));
  if(!shape.edges[i]) i=shape.edges.map((e,j)=>e?j:-1).filter(j=>j>=0).reduce((best,j)=>Math.abs(j-i)<Math.abs(best-i)?j:best);
  const edge=shape.edges[i], target=edge.low+(edge.high-edge.low)*clamp(lane);
  // Choose actual luminous material along the swing, instead of projecting a tangent into empty space.
  const score=p=>Math.abs(p[3]-u)*420+Math.abs(p[4]-target)*2;
  const point=edge.samples.reduce((best,p)=>score(p)<score(best)?p:best);
  return [point[0],point[1]];
}

function surfaceBolt(random,shape,start,span,lane) {
  return [0,.17,.32,.48,.63,.81,1].map((t,i)=>surfacePoint(shape,
    Math.min(.985,start+span*t),(typeof lane==='function'?lane(Math.min(.985,start+span*t)):lane)+(i===0?0:random.range(-.055,.055))));
}

export function draw(p,time,options) {
  const frameIndex=Math.floor(time*40+1e-6);
  const shape=shapes[options.motion][frameIndex];
  if(!shape) return;
  const stage=frameIndex-2;
  const style=options.style || 'edge';
  const power={edge:.3,flash:.65,flow:.85,storm:1}[style];
  // Joined, angular channels form the light itself, rather than lines over a solid crescent.
  for(const [x,y,alpha,u,d] of options.layer==='discharge'?[]:shape.pixels) {
    const edge=shape.edges[Math.min(47,Math.floor(u*48))];
    if(!edge) {p.blend(x,y,C[4],alpha/255);continue;}
    const across=clamp((d-edge.low)/Math.max(2,edge.high-edge.low));
    // Every treatment retains the complete original alpha, including brush tails.
    const current=channels(u,stage)[0];
    const vein=Math.abs(across-current);
    let color;
    if(style==='edge') color=across>.68?C[6]:across>.27?C[5]:C[3];
    if(style==='flash') color=across>.25?C[6]:C[4];
    if(style==='flow') color=vein<.085?C[6]:across>.6?C[5]:across>.24?C[3]:C[2];
    if(style==='storm') color=vein<.13?C[6]:Math.abs(across-channels(u,stage)[1])<.09?C[5]:C[3];
    p.blend(x,y,frameIndex===2?C[6]:color,alpha/255*(frameIndex<4?1:frameIndex===4?.85:.45));
    if(alpha>130 && x%8===0 && y%8===0) p.glow(x,y,8,C[3],(.035+power*.025)*(frameIndex<4?1:frameIndex===4?.7:.3));
  }

  // Only broken inner-bank fragments linger, never a second complete crescent.
  if(frameIndex>=4 && options.layer!=='discharge') {
    const previous=shapes[options.motion][3];
    for(const [x,y,a,u,d] of previous.pixels) {
      const e=previous.edges[Math.min(47,Math.floor(u*48))];
      if(!e) continue;
      const v=(d-e.low)/Math.max(2,e.high-e.low);
      const keep=frameIndex===4 ? (u>.53&&u<.66)||(u>.77&&u<.86) : u>.79&&u<.85;
      if(keep && v>.18 && v<.35) p.blend(x-2,y+2,C[3],a/255*(frameIndex===4?.50:.18));
    }
  }
  if(options.layer==='body' || frameIndex===2) return;
  const random=new Rng(options.seed);
  for(const [index,start] of (frameIndex===3?[.38,.72]:frameIndex===4?[.66,.82]:[.83]).entries()) {
    const span=(frameIndex===3?[.12,.10]:frameIndex===4?[.08,.06]:[.04])[index];
    const bolt=zigzag(random,0,0,70,random.range(-4,4),.10,0);
    const paths=[{pts:bolt.paths[0].pts,w:1}];
    for(const [at,length,side] of [[.45,16,-1]]) {
      const k=Math.floor(at*(paths[0].pts.length-1)),r=paths[0].pts[k];
      const fork=zigzag(random,r[0],r[1],r[0]+length,r[1]+side*random.range(6,10),.10,0);
      paths.push({pts:fork.paths[0].pts,w:.55});
    }
    for(const path of paths) {
      const pts=path.pts.map(([x,y])=>{
        const u=Math.min(.98,start+x/70*span);
        const core=surfacePoint(shape,u,[.48,.72,.38][index]),inside=surfacePoint(shape,u,.05);
        const dx=core[0]-inside[0],dy=core[1]-inside[1],len=Math.hypot(dx,dy)||1;
        return [core[0]+dx/len*y*.7,core[1]+dy/len*y*.7];
      });
      inkCurrent(p,pts,path.w*(frameIndex===3?.8:frameIndex===4?.55:.25),index);
    }
  }
}

function inkCurrent(p,pts,width,index) {
  for(let i=0;i<pts.length-1;i++) {
    const [x,y]=pts[i],[ex,ey]=pts[i+1],dx=ex-x,dy=ey-y,len=Math.hypot(dx,dy)||1;
    const t=i/(pts.length-1),nt=(i+1)/(pts.length-1);
    const radius=t=>width*(.22+1.25*Math.pow(1-t,.65))*(.8+.27*Math.sin(t*19+index));
    const r=radius(t),r2=radius(nt),nx=-dy/len,ny=dx/len;
    for(const [scale,color] of [[1.65,C[2]],[1,C[4]],[.38,t<.62?C[6]:C[4]]]) {
      p.poly([[x+nx*r*scale,y+ny*r*scale],[ex+nx*r2*scale,ey+ny*r2*scale],
              [ex-nx*r2*scale,ey-ny*r2*scale],[x-nx*r*scale,y-ny*r*scale]],color);
    }
    if(i%4===0) p.glow(x,y,4+width*2,C[3],.18*width*(1-t));
  }
}

export function bake() {
  mkdirSync(output,{recursive:true});
  for(const motion of ['ground','air','down']) {
    const sheet=new Uint8Array(6144*448*4);
    for(let i=0;i<12;i++) {
      const frame=createFrame(512,448),pixels=new Uint8Array(512*448*4);
      draw(painterFor(frame),i/40,{motion,seed:31,style:'edge'});
      composite(frame,pixels,null);
      for(let y=0;y<448;y++)sheet.set(pixels.subarray(y*512*4,(y+1)*512*4),(y*6144+i*512)*4);
    }
    writeFileSync(new URL(motion+'.png',output),encodePNG(6144,448,sheet));
  }
}
if(process.argv[1]===fileURLToPath(import.meta.url)) bake();
