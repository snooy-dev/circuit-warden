// Bolt subdivision and layered inking use pixelfx's Sprite Fusion lightning helpers.
// MIT License, Copyright (c) 2026 Hugo Duprez, https://www.spritefusion.com/pixel-art-vfx/lightning
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { createFrame, painterFor, composite, hex, Rng } from '../../.local-tools/pixelfx/src/core/index.js';
import { zigzag, stroke } from '../../.local-tools/pixelfx/src/fx/lightning/_lib.js';
import { encodePNG } from '../../.local-tools/pixelfx/tools/lib/png.mjs';

export const styles = [
  { id: '01-filament', name: '가는 전류', description: '검광 안을 흐르는 가는 청백색 전류', core: '#dcffff', rim: '#00c3ed' },
  { id: '02-fork', name: '갈래 방전', description: '검광의 전류가 가장자리에서 갈라지는 날', core: '#a3fdfd', rim: '#007bdb' },
  { id: '03-echo', name: '이중 잔광', description: '같은 검광 안에서 나란히 흐르는 두 전류', core: '#dcffff', rim: '#0091e5' },
  { id: '04-pulse', name: '분절 전류', description: '검광을 따라 이동하며 끊어지는 전류 마디', core: '#a3fdfd', rim: '#00c3ed' },
  { id: '05-surge', name: '순간 과전류', description: '굵은 백색 전류와 청록색 절단면', core: '#ffffff', rim: '#00abea' },
];

export const meta = {
  name: 'Warden electric blade discharge', size: [256, 224], origin: [0, 0],
  desc: 'Cyan current follows the blade sweep and leaves short tangential sparks as the slash fades.',
  tags: ['electric', 'melee', 'directional', 'one-shot'],
  duration: .22, loop: false, fps: 50, bg: 'dark',
  options: { style: 0, motion: 'ground', seed: 31 },
};

// Both the luminous ribbon and its branches use paths measured inside the source alpha.
const geometry = JSON.parse(readFileSync(new URL('../../art/warden/electric-sprite-options/paths.json', import.meta.url)));

function ribbon(painter, points, widths, color) {
  const left = [], right = [];
  for (let i = 0; i < points.length; i++) {
    const previous = points[Math.max(0,i-1)], next = points[Math.min(points.length-1,i+1)];
    const length = Math.hypot(next[0]-previous[0],next[1]-previous[1]) || 1;
    const nx = -(next[1]-previous[1])/length, ny = (next[0]-previous[0])/length;
    left.push([points[i][0]+nx*widths[i],points[i][1]+ny*widths[i]]);
    right.push([points[i][0]-nx*widths[i],points[i][1]-ny*widths[i]]);
  }
  painter.poly([...left,...right.reverse()],color);
}

export function draw(painter, time, options) {
  if (time < .04 || time >= .20) return;
  const style = styles[options.style];
  const colors = ['#00193e','#002b64','#0050b1',style.rim,'#00daf2','#5bf7f9',style.core,'#ffffff'].map(hex);
  const residual = time >= .08;
  const raw = geometry[options.motion][residual ? 1 : 0];
  const cooling = Math.max(0,1-Math.max(0,time-.10)/.10);
  const first = time < .12 ? 0 : Math.floor((1-cooling)*raw.length*.8);
  const random = new Rng(options.seed + options.style*137);
  const points = [], widths = [];
  for (let i=first; i<raw.length; i++) {
    const before = raw[Math.max(0,i-1)], after = raw[Math.min(raw.length-1,i+1)];
    const length = Math.hypot(after[0]-before[0],after[1]-before[1]) || 1;
    const nx = -(after[1]-before[1])/length, ny = (after[0]-before[0])/length;
    const u = (i-first)/Math.max(1,raw.length-first-1);
    const pulse = .75+.25*Math.cos(u*8-time*60);
    const jag = random.range(-1,1)*(residual?.5:1.2);
    points.push([raw[i][0]+nx*jag,raw[i][1]+ny*jag]);
    const taper = Math.pow(Math.sin(Math.PI*u),.65);
    const width = Math.min(residual?1.6:3.6,Math.max(1,raw[i][2]*.19));
    widths.push(width*taper*pulse*cooling*(options.style===4?1.25:1));
  }
  if (points.length < 3) return;
  // The blue body, cyan cutting edge and white current share every bend and taper.
  const segmentLength = time >= .12 ? 4 : points.length;
  for (let start=0;start<points.length-1;start+=segmentLength+2) {
    const segment = points.slice(start,start+segmentLength);
    const thickness = widths.slice(start,start+segmentLength);
    ribbon(painter,segment,thickness.map(w=>w*1.65),colors[3]);
    ribbon(painter,segment,thickness,colors[4]);
    ribbon(painter,segment,thickness.map(w=>w*.5),colors[6]);
  }
  for (let i=1;i<points.length-1;i+=3) {
    painter.glow(points[i][0],points[i][1],widths[i]*3+2,colors[4],.13*cooling);
  }
  // Short forks grow out of the same current, then rejoin the wake or peel off at its exit.
  const branchCount = time >= .12 ? 0 : options.style === 1 ? 5 : options.style === 4 ? 4 : 2;
  for (let branch=0;branch<branchCount;branch++) {
    const fraction = .24 + branch*.52/branchCount + Math.min(.12,(time-.04)*1.5);
    const index = Math.min(points.length-2,Math.floor(fraction*(points.length-1)));
    const start = points[index], next = points[Math.min(points.length-1,index+2)];
    const length = Math.hypot(next[0]-start[0],next[1]-start[1]) || 1;
    const tx = (next[0]-start[0])/length, ty = (next[1]-start[1])/length;
    const side = branch%2 ? -1 : 1;
    const reach = (options.style===1 ? 8 : 5)*cooling;
    const end = [start[0]+tx*reach-ty*side*widths[index]*1.5,
                 start[1]+ty*reach+tx*side*widths[index]*1.5];
    const bolt = zigzag(random,...start,...end,.12,.15);
    stroke(painter,bolt,cooling,colors,.36,{light:.12});
  }
  if (options.style===2 && time < .12) {
    const twin=points.map((point,i)=>[point[0]+widths[i]*1.2,point[1]-widths[i]*.6]);
    ribbon(painter,twin,widths.map(w=>w*.24),colors[5]);
  }
  if (options.style===3) {
    for(let i=2;i<points.length-2;i+=6) {
      painter.line(points[i-1][0],points[i-1][1],points[i+1][0],points[i+1][1],colors[3]);
      painter.dot(points[i+1][0],points[i+1][1],colors[7],cooling);
    }
  }
}

export function renderLayers() {
  const root = new URL('../../art/warden/electric-sprite-options/', import.meta.url);
  mkdirSync(root,{recursive:true});
  for (const [index,style] of styles.entries()) {
    const folder = new URL(style.id + '/',root);
    mkdirSync(folder,{recursive:true});
    for (const motion of ['ground','air','down']) {
      const width = 256 * 12, sheet = new Uint8Array(width * 224 * 4);
      for (let frameIndex = 0; frameIndex < 12; frameIndex++) {
        const frame = createFrame(256,224);
        draw(painterFor(frame),frameIndex/50,{style:index,motion,seed:31});
        const pixels = new Uint8Array(256*224*4);
        composite(frame,pixels,null);
        for (let y=0; y<224; y++) sheet.set(pixels.subarray(y*256*4,(y+1)*256*4),(y*width+frameIndex*256)*4);
      }
      writeFileSync(new URL(motion+'-discharge.png',folder),encodePNG(width,224,sheet));
    }
  }
  writeFileSync(new URL('styles.json',root),JSON.stringify(styles,null,2)+'\n');
}

if (process.argv[1] === fileURLToPath(import.meta.url)) renderLayers();
