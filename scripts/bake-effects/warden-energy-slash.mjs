// Lightning subdivision and inking adapted from Sprite Fusion's open-source lightning.
// MIT License, Copyright (c) 2026 Hugo Duprez, https://www.spritefusion.com/pixel-art-vfx/lightning
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { createFrame, painterFor, composite, hex, Rng } from '../../.local-tools/pixelfx/src/core/index.js';
import { zigzag, stroke } from '../../.local-tools/pixelfx/src/fx/lightning/_lib.js';
import { encodePNG } from '../../.local-tools/pixelfx/tools/lib/png.mjs';

const root = new URL('../../art/warden/electric-energy-slash/',import.meta.url);
const materials = JSON.parse(readFileSync(new URL('blade-material.json',root)));
const clamp = x => Math.max(0,Math.min(1,x));
const C = ['#00163d','#003877','#007bd6','#00bce7','#00e1f3','#79ffff','#d7ffff','#ffffff'].map(hex);
export const meta = { name:'Warden electric energy slash',size:[256,224],origin:[0,0],
  duration:.24,loop:false,fps:50,bg:'dark',tags:['electric','melee','directional'],
  desc:'A translucent blue energy blade with a hot cyan edge and discharges rooted in its leading face.',
  options:{motion:'ground',seed:31} };

const shapes={};
for(const [motion,pixels] of Object.entries(materials)) {
  const buckets=Array.from({length:48},()=>[]);
  for(const p of pixels) if(p[2]>90) buckets[Math.min(47,Math.floor(p[3]*48))].push(p);
  const edges=buckets.map((bucket,i)=>{
    const group=[...buckets[Math.max(0,i-1)],...bucket,...buckets[Math.min(47,i+1)]];
    group.sort((a,b)=>a[4]-b[4]);
    return group.length ? {low:group[0][4],high:group.at(-1)[4],edge:group[Math.floor((group.length-1)*.9)]} : null;
  });
  shapes[motion]={pixels,edges};
}

function edgeAt(shape,u,offset=0) {
  let i=Math.max(0,Math.min(47,Math.round(u*47)));
  while(!shape.edges[i] && i>0) i--;
  const p=shape.edges[i].edge;
  return [p[0]+Math.cos(p[5])*offset,p[1]+Math.sin(p[5])*offset];
}

export function draw(p,time,options) {
  if(time<.04 || time>=.22) return;
  const stage=Math.floor((time-.04)*50+1e-6), shape=shapes[options.motion];
  const fade=[1,1,.85,.62,.39,.23,.12,.065,.025][stage];
  const cleared=[0,0,.10,.26,.42,.58,.70,.81,.9][stage];
  // The hot outer face and cooler transparent wake use the same uncut source silhouette.
  for(const [x,y,alpha,u,d] of shape.pixels) {
    if(u<cleared) continue;
    const edge=shape.edges[Math.min(47,Math.floor(u*48))];
    if(!edge) continue;
    const across=clamp((d-edge.low)/Math.max(2,edge.high-edge.low));
    const energy=Math.sin(u*22+d*.44-stage*.8)*.5+Math.sin(u*41-d*.21+stage)*.25;
    const hot=across+energy*.20;
    const pulse=energy>.48 && across>.32 && across<.72;
    const color=hot>.83 ? C[6] : hot>.68 || pulse ? C[5] : hot>.38 ? C[4] : hot>.19 ? C[3] : C[2];
    const opacity=alpha/255*fade*(.22+.78*Math.pow(across,.6));
    p.blend(x,y,color,opacity);
    if(alpha>130 && x%4===0 && y%4===0) p.glow(x,y,5,C[3],.09*fade);
  }
  // Long electrical paths leave and re-enter the hot edge; their roots share its light.
  const random=new Rng(options.seed+stage*71);
  for(const [index,start] of [.40,.72].entries()) {
    if(stage>(index===0?3:6) || start+.20<cleared) continue;
    const activeStart=Math.max(start,cleared);
    const from=edgeAt(shape,activeStart,-3);
    const middle=edgeAt(shape,Math.min(.96,activeStart+.08),index===0?4:3);
    const to=edgeAt(shape,Math.min(.98,start+.20),-2);
    const a=zigzag(random,...from,...middle,.13,0);
    const b=zigzag(random,...middle,...to,.14,0);
    const bolt={paths:[{pts:[...a.paths[0].pts,...b.paths[0].pts.slice(1)],w:1}]};
    stroke(p,bolt,Math.max(.1,1-stage*.15),C,.54,{light:.23*fade,a:Math.min(1,fade*1.7)});
    p.glow(...from,6,C[4],.5*fade);
    if(index===0 && stage<3) {
      const end=edgeAt(shape,start+.18,8);
      const fork=zigzag(random,...middle,...end,.15,0);
      stroke(p,fork,.8,C,.32,{light:.13,a:fade});
    }
  }
}

export function bake() {
  mkdirSync(root,{recursive:true});
  for(const motion of ['ground','air','down']) {
    const width=256*12, sheet=new Uint8Array(width*224*4);
    for(let i=0;i<12;i++) {
      const frame=createFrame(256,224), pixels=new Uint8Array(256*224*4);
      draw(painterFor(frame),i/50,{motion,seed:31});
      composite(frame,pixels,null);
      for(let y=0;y<224;y++) sheet.set(pixels.subarray(y*256*4,(y+1)*256*4),(y*width+i*256)*4);
    }
    writeFileSync(new URL(motion+'-material.png',root),encodePNG(width,224,sheet));
  }
}
if(process.argv[1]===fileURLToPath(import.meta.url)) bake();
