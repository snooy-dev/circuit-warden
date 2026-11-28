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
  duration:.30,loop:false,fps:40,bg:'dark',tags:['electric','melee','directional'],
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
    return group.length ? {low:group[0][4],high:group.at(-1)[4],edge:group[Math.floor((group.length-1)*.9)],samples:group} : null;
  });
  return {pixels,edges};
}
const triangle=(u,center,width)=>Math.max(0,1-Math.abs(u-center)/width);
function sculptBlade(pixels,index) {
  const source=makeShape(pixels);
  if(!source) return null;
  const residual=index>=4;
  const cut=pixels.filter(p=>{
    const edge=source.edges[Math.min(47,Math.floor(p[3]*48))];
    if(!edge) return false;
    const v=clamp((p[4]-edge.low)/Math.max(2,edge.high-edge.low));
    const u=p[3];
    // Two unequal tears enter from the inner edge, leaving one broad continuous cutting face.
    const bite=residual ? .42*triangle(u,.55,.15) :
      .76*triangle(u,.34,.13)+.78*triangle(u,.69,.12)+.38*triangle(u,.85,.065);
    const tail=residual ? .15 : .16*triangle(u,.13,.12);
    return v>=bite+tail;
  });
  return makeShape(cut);
}
for(const [motion,frames] of Object.entries(materials)) shapes[motion]=frames.map((pixels,index)=>{
  const shape=sculptBlade(pixels,index);
  if(shape) {
    const axis=motion==='down'?1:0;
    shape.tipU=shape.pixels.filter(p=>p[2]>150).reduce((best,p)=>p[axis]>best[axis]?p:best)[3];
  }
  return shape;
});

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
    Math.min(.985,start+span*t),lane+(i===0?0:random.range(-.12,.12))));
}

export function draw(p,time,options) {
  const frameIndex=Math.floor(time*40+1e-6);
  const shape=shapes[options.motion][frameIndex];
  if(!shape) return;
  const stage=frameIndex-2;
  // A broad energy face with torn inner banks replaces the original brush silhouette.
  for(const [x,y,alpha,u,d] of shape.pixels) {
    const edge=shape.edges[Math.min(47,Math.floor(u*48))];
    if(!edge) continue;
    const across=clamp((d-edge.low)/Math.max(2,edge.high-edge.low));
    const energy=Math.sin(u*22+d*.44-stage*.8)*.5+Math.sin(u*41-d*.21+stage)*.25;
    const hot=across+energy*.20;
    const pulse=energy>.48 && across>.32 && across<.72;
    const color=hot>.83 ? C[6] : hot>.68 || pulse ? C[5] : hot>.38 ? C[4] : hot>.19 ? C[3] : C[2];
    const opacity=alpha/255*(.58+.42*Math.pow(across,.6));
    p.blend(x,y,color,opacity);
    if(alpha>130 && x%8===0 && y%8===0) p.glow(x,y,10,C[3],.09);
  }
  if(frameIndex<4) {
    const u=shape.tipU;
    const left=surfacePoint(shape,u-.025,.94),edge=surfacePoint(shape,u,.98);
    const inner=surfacePoint(shape,u,.82),right=surfacePoint(shape,u+.025,.94);
    const dx=edge[0]-inner[0],dy=edge[1]-inner[1],length=Math.hypot(dx,dy)||1;
    const tip=[edge[0]+dx/length*6,edge[1]+dy/length*6];
    p.poly([left,tip,right,inner],C[4]);
    p.poly([left,tip,right],C[6]);
  }
  // Several fine discharges share the current source frame's edge and lifetime.
  const random=new Rng(options.seed+frameIndex*71);
  const residual=frameIndex>=4;
  const starts=residual ? [.10,.27,.44,.63,.79] : [.08,.16,.23,.31,.39,.47,.55,.63,.71,.79,.86,.92];
  for(const [index,anchor] of starts.entries()) {
    const start=clamp(anchor+(frameIndex%2)*.018+random.range(-.006,.006));
    const span=(residual?.18:.15)+(index%4)*.025;
    const lane=.50+(index%3)*.15;
    const points=surfaceBolt(random,shape,start,span,lane);
    const colors=dischargeColors[(index+frameIndex)%dischargeColors.length];
    stroke(p,{paths:[{pts:points,w:1}]},.88,colors,.30,{light:.025,a:1});
    p.glow(...points[0],4,colors[4],.08);
    if(index%2===frameIndex%2) {
      const branch=surfaceBolt(random,shape,start+span*.32,span*.68,.28+(index%2)*.12);
      branch[0]=points[2];
      // Only a few branches peel off; they still follow the curved edge instead of flying tangent to it.
      if(index%4===frameIndex%4) {
        for(let j=1;j<branch.length;j++) {
          const u=Math.min(.985,start+span*(.32+.68*j/(branch.length-1)));
          const edge=surfacePoint(shape,u,.98), inside=surfacePoint(shape,u,.65);
          const dx=edge[0]-inside[0],dy=edge[1]-inside[1],length=Math.hypot(dx,dy)||1;
          const lift=Math.sin(j/(branch.length-1)*Math.PI*.8)*(residual?3:6);
          branch[j]=[edge[0]+dx/length*lift,edge[1]+dy/length*lift];
        }
      }
      stroke(p,{paths:[{pts:branch,w:1}]},.7,dischargeColors[(index+1)%3],.24,{light:.02,a:1});
    }
  }
  // Sparse short crackles have their own seed, so the established long currents stay unchanged.
  const crackleRandom=new Rng(options.seed+frameIndex*193+907);
  for(let i=0;i<(residual?2:5);i++) {
    const u=.12+i*(residual?.35:.16)+crackleRandom.range(-.035,.035);
    const outer=i%2===frameIndex%2;
    const lane=outer?.96:crackleRandom.range(.3,.65);
    const root=surfacePoint(shape,u,lane), next=surfacePoint(shape,u+.055,lane);
    const dx=next[0]-root[0],dy=next[1]-root[1],distance=Math.hypot(dx,dy);
    if(distance<1) continue;
    const tx=dx/distance,ty=dy/distance;
    const edge=surfacePoint(shape,u,.98),inside=surfacePoint(shape,u,.45);
    const radial=Math.hypot(edge[0]-inside[0],edge[1]-inside[1])||1;
    const nx=(edge[0]-inside[0])/radial,ny=(edge[1]-inside[1])/radial;
    const length=crackleRandom.range(4,residual?7:10);
    const bend=outer?crackleRandom.range(1.5,3):crackleRandom.range(-1.5,1.5);
    const points=[[0,0],[.35,bend],[.58,-bend*.25],[1,bend*.4]]
      .map(([t,n])=>[root[0]+tx*length*t+nx*n,root[1]+ty*length*t+ny*n]);
    stroke(p,{paths:[{pts:points,w:1}]},.7,dischargeColors[(i+frameIndex+1)%3],.22,{light:.015,a:1});
  }
}

export function bake() {
  mkdirSync(root,{recursive:true});
  for(const motion of ['ground','air','down']) {
    const width=512*12, sheet=new Uint8Array(width*448*4);
    for(let i=0;i<12;i++) {
      const frame=createFrame(512,448), pixels=new Uint8Array(512*448*4);
      draw(painterFor(frame),i/40,{motion,seed:31});
      composite(frame,pixels,null);
      for(let y=0;y<448;y++) sheet.set(pixels.subarray(y*512*4,(y+1)*512*4),(y*width+i*512)*4);
    }
    writeFileSync(new URL(motion+'-material.png',root),encodePNG(width,448,sheet));
  }
}
if(process.argv[1]===fileURLToPath(import.meta.url)) bake();
