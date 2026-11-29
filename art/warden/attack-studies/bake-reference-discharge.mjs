import {createV4Discharge} from './reference-discharge.mjs';
// Lightning subdivision and inking adapted from Sprite Fusion's open-source lightning.
// MIT License, Copyright (c) 2026 Hugo Duprez, https://www.spritefusion.com/pixel-art-vfx/lightning
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { createFrame, painterFor, composite, hex, Rng } from '../../../.local-tools/pixelfx/src/core/index.js';
import { stroke } from '../../../.local-tools/pixelfx/src/fx/lightning/_lib.js';
import { encodePNG } from '../../../.local-tools/pixelfx/tools/lib/png.mjs';

const root = new URL('./inputs/',import.meta.url);
const output = new URL('./reference-discharge/',import.meta.url);
const styles = ['edge','flash','flow','storm'];
const materials = JSON.parse(readFileSync(new URL('source-frames.json',root)));
const clamp = x => Math.max(0,Math.min(1,x));
const C = ['#071657','#0034a5','#005fe5','#00b5f5','#4cddff','#c3f7ff','#e6fbff','#ffffff'].map(hex);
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
  const style='edge';
  const glowPower=.3;
  // Joined, angular channels form the light itself, rather than lines over a solid crescent.
  for(const [x,y,alpha,u,d] of options.layer==='discharge'?[]:shape.pixels) {
    const edge=shape.edges[Math.min(47,Math.floor(u*48))];
    if(!edge) {p.blend(x,y,C[4],alpha/255);continue;}
    const across=clamp((d-edge.low)/Math.max(2,edge.high-edge.low));
    // Every treatment retains the complete original alpha, including brush tails.
    const current=channels(u,stage)[0];
    const vein=Math.abs(across-current);
    let color;
    if(style==='edge') color=across>.76?C[7]:across>.57?C[5]:across>.30?C[3]:C[2];
    if(style==='flash') color=across>.25?C[6]:C[4];
    if(style==='flow') color=vein<.085?C[6]:across>.6?C[5]:across>.24?C[3]:C[2];
    if(style==='storm') color=vein<.13?C[6]:Math.abs(across-channels(u,stage)[1])<.09?C[5]:C[3];
    p.blend(x,y,color,alpha/255);
    if(alpha>130 && x%8===0 && y%8===0) p.glow(x,y,8,C[3],.035+glowPower*.025);
  }

  const center=options.motion==='down'?[258,254]:options.motion==='ground'?[268,228]:[275,225];
  const angleMin=Math.min(...shape.pixels.map(q=>q[5])),angleMax=Math.max(...shape.pixels.map(q=>q[5]));
  const v4time=[0,0,.15,.20,.40,.45][frameIndex];
  const v4=createV4Discharge((s,radius,angle)=>{
    const {head,tail}=v4.state(v4time);
    const u=clamp(.08+.84*(angle-tail)/Math.max(.01,head-tail));
    const edge=shape.edges[Math.min(47,Math.floor(u*48))];
    if(!edge)return surfacePoint(shape,u,.98);
    const normal=angleMin+(angleMax-angleMin)*u;
    const radial=Math.max(...edge.samples.map(q=>Math.hypot(q[0]-center[0],q[1]-center[1])));
    const thickness=Math.max(2,(edge.high-edge.low)*2);
    const offset=(radius-s.R)*(radius<s.R?Math.min(1,thickness/18):1);
    return [center[0]+Math.cos(normal)*(radial+offset),center[1]+Math.sin(normal)*(radial+offset)];
  });
  v4.draw(p,v4time,{seed:7,radius:72,palette:['#071657','#0034a5','#005fe5','#00b5f5','#4cddff','#c3f7ff','#ffffff']});
}

export function bake() {
  mkdirSync(output,{recursive:true});
  for(const layer of ['combined','discharge']) for(const motion of ['ground','air','down']) {
    const width=512*12, sheet=new Uint8Array(width*448*4);
    for(let i=0;i<12;i++) {
      const frame=createFrame(512,448), pixels=new Uint8Array(512*448*4);
      draw(painterFor(frame),i/40,{motion,seed:7,layer});
      composite(frame,pixels,null);
      // Preserve even alpha=1 source tails through compositor quantization.
      for(const [x,y,a] of (layer==='combined'?materials[motion][i]:[]) || []) {
        const at=(y*512+x)*4;
        if(pixels[at+3]===0) {pixels[at]=0;pixels[at+1]=188;pixels[at+2]=231;}
        pixels[at+3]=Math.max(a,pixels[at+3]);
      }
      for(let y=0;y<448;y++) sheet.set(pixels.subarray(y*512*4,(y+1)*512*4),(y*width+i*512)*4);
    }
    writeFileSync(new URL(motion+(layer==='discharge'?'-discharge':'')+'.png',output),encodePNG(width,448,sheet));
  }
}
if(process.argv[1]===fileURLToPath(import.meta.url)) bake();
