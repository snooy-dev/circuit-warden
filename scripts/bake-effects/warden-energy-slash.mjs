// Lightning subdivision and inking adapted from Sprite Fusion's open-source lightning.
// MIT License, Copyright (c) 2026 Hugo Duprez, https://www.spritefusion.com/pixel-art-vfx/lightning
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { createFrame, painterFor, composite, hex, Rng } from '../../.local-tools/pixelfx/src/core/index.js';
import { stroke } from '../../.local-tools/pixelfx/src/fx/lightning/_lib.js';
import { encodePNG } from '../../.local-tools/pixelfx/tools/lib/png.mjs';

const root = new URL('../../art/warden/electric-energy-slash/',import.meta.url);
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
  duration:.24,loop:false,fps:50,bg:'dark',tags:['electric','melee','directional'],
  desc:'A translucent blue energy blade with a hot cyan edge and discharges rooted in its leading face.',
  options:{motion:'ground',seed:31} };

const shapes={};
function makeShape(pixels) {
  if(!pixels.length) return null;
  const buckets=Array.from({length:48},()=>[]);
  for(const p of pixels) if(p[2]>90) buckets[Math.min(47,Math.floor(p[3]*48))].push(p);
  const edges=buckets.map((bucket,i)=>{
    const group=[...buckets[Math.max(0,i-1)],...bucket,...buckets[Math.min(47,i+1)]];
    group.sort((a,b)=>a[4]-b[4]);
    return group.length ? {low:group[0][4],high:group.at(-1)[4],edge:group[Math.floor((group.length-1)*.9)]} : null;
  });
  return {pixels,edges};
}
for(const [motion,frames] of Object.entries(materials)) shapes[motion]=frames.map(makeShape);

function flowAt(shape,u) {
  let i=Math.max(0,Math.min(47,Math.round(u*47)));
  if(!shape.edges[i]) i=shape.edges.map((e,j)=>e?j:-1).filter(j=>j>=0).reduce((best,j)=>Math.abs(j-i)<Math.abs(best-i)?j:best);
  const p=shape.edges[i].edge;
  const nx=Math.cos(p[5]),ny=Math.sin(p[5]);
  // Increasing angle follows the swing: side top→front→bottom, down right→bottom→left.
  return {root:[p[0]-nx,p[1]-ny],tangent:[-ny,nx],normal:[nx,ny]};
}

function forwardBolt(random,root,tangent,normal,length,spread) {
  const progress=[0,.23,.43,.59,.79,1];
  const lateral=[0,random.range(-1.8,1.8),spread,spread*.2,
    spread*.65+random.range(-1,1),spread*.35];
  return progress.map((u,i)=>[root[0]+tangent[0]*length*u+normal[0]*lateral[i],
                            root[1]+tangent[1]*length*u+normal[1]*lateral[i]]);
}

export function draw(p,time,options) {
  const frameIndex=Math.floor(time*50+1e-6);
  const shape=shapes[options.motion][frameIndex];
  if(!shape) return;
  const stage=frameIndex-2;
  // The hot outer face and cooler transparent wake use the same uncut source silhouette.
  for(const [x,y,alpha,u,d] of shape.pixels) {
    const edge=shape.edges[Math.min(47,Math.floor(u*48))];
    if(!edge) continue;
    const across=clamp((d-edge.low)/Math.max(2,edge.high-edge.low));
    const energy=Math.sin(u*22+d*.44-stage*.8)*.5+Math.sin(u*41-d*.21+stage)*.25;
    const hot=across+energy*.20;
    const pulse=energy>.48 && across>.32 && across<.72;
    const color=hot>.83 ? C[6] : hot>.68 || pulse ? C[5] : hot>.38 ? C[4] : hot>.19 ? C[3] : C[2];
    const opacity=alpha/255*(.22+.78*Math.pow(across,.6));
    p.blend(x,y,color,opacity);
    if(alpha>130 && x%8===0 && y%8===0) p.glow(x,y,10,C[3],.09);
  }
  // Several fine discharges share the current source frame's edge and lifetime.
  const random=new Rng(options.seed+frameIndex*71);
  const residual=frameIndex>=4;
  const starts=residual ? [.10,.27,.44,.63,.79] : [.08,.16,.23,.31,.39,.47,.55,.63,.71,.79,.86,.92];
  for(const [index,anchor] of starts.entries()) {
    const start=clamp(anchor+(frameIndex%2)*.018+random.range(-.006,.006));
    const {root,tangent,normal}=flowAt(shape,start);
    const length=(residual?18:24)+(index%4)*4;
    const points=forwardBolt(random,root,tangent,normal,length,3+(index%3)*1.5);
    const colors=dischargeColors[(index+frameIndex)%dischargeColors.length];
    stroke(p,{paths:[{pts:points,w:1}]},.88,colors,.30,{light:.025,a:1});
    p.glow(...root,4,colors[4],.08);
    if(index%2===frameIndex%2) {
      const branch=forwardBolt(random,points[2],tangent,normal,length*.85,6+(index%2)*3);
      stroke(p,{paths:[{pts:branch,w:1}]},.7,dischargeColors[(index+1)%3],.24,{light:.02,a:1});
    }
  }
}

export function bake() {
  mkdirSync(root,{recursive:true});
  for(const motion of ['ground','air','down']) {
    const width=512*12, sheet=new Uint8Array(width*448*4);
    for(let i=0;i<12;i++) {
      const frame=createFrame(512,448), pixels=new Uint8Array(512*448*4);
      draw(painterFor(frame),i/50,{motion,seed:31});
      composite(frame,pixels,null);
      for(let y=0;y<448;y++) sheet.set(pixels.subarray(y*512*4,(y+1)*512*4),(y*width+i*512)*4);
    }
    writeFileSync(new URL(motion+'-material.png',root),encodePNG(width,448,sheet));
  }
}
if(process.argv[1]===fileURLToPath(import.meta.url)) bake();
