// Directional tapered discharge ribbons rendered with pixelfx's polygon and light painters.
// MIT License, Copyright (c) 2026 Hugo Duprez, https://www.spritefusion.com/pixel-art-vfx/lightning
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { createFrame, painterFor, composite, hex, Rng } from '../../.local-tools/pixelfx/src/core/index.js';
import { encodePNG } from '../../.local-tools/pixelfx/tools/lib/png.mjs';

export const styles = [
  { id: '01-filament', name: '전류 칼날', description: '넓은 청백색 검광에서 뻗는 두 줄의 전류', core: '#dcffff', rim: '#00c3ed' },
  { id: '02-fork', name: '갈래 방전', description: '검광의 꺾인 끝에서 크게 갈라지는 방전', core: '#bcffff', rim: '#007bdb' },
  { id: '03-echo', name: '이중 잔광', description: '칼날을 따라 벌어지는 길고 짧은 두 잔광', core: '#dcffff', rim: '#0091e5' },
  { id: '04-pulse', name: '찢긴 전류', description: '검광의 안쪽이 비대칭으로 찢어지는 전류', core: '#bdfcfd', rim: '#00c3ed' },
  { id: '05-surge', name: '순간 과전류', description: '넓은 백색 섬광에서 빠져나오는 굵은 전류', core: '#ffffff', rim: '#00abea' },
];

export const meta = {
  name: 'Warden electric blade discharge', size: [256, 224], origin: [0, 0],
  desc: 'Cyan current follows the blade sweep and leaves short tangential sparks as the slash fades.',
  tags: ['electric', 'melee', 'directional', 'one-shot'],
  duration: .22, loop: false, fps: 50, bg: 'dark',
  options: { style: 0, motion: 'ground', seed: 31 },
};

// The original silhouette supplies the broad blade. These paths anchor discharges in it.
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

function basis(raw, fraction) {
  const i = Math.max(1,Math.min(raw.length-2,Math.round(fraction*(raw.length-1))));
  const start = raw[i], before = raw[i-1], after = raw[i+1];
  const length = Math.hypot(after[0]-before[0],after[1]-before[1]) || 1;
  return { start, tx:(after[0]-before[0])/length, ty:(after[1]-before[1])/length };
}

function electricBlade(painter, points, width, colors, brightness) {
  const taper = points.map((_,i)=>width*Math.pow(1-i/(points.length-1),.8));
  // A wide root shares the blade's white fill; only its emerging tip becomes a thin bolt.
  ribbon(painter,points,taper.map(w=>w+(.25*brightness)),colors[0]);
  ribbon(painter,points,taper.map(w=>w*.82),colors[1]);
  ribbon(painter,points,taper.map(w=>w*.58),colors[2]);
  for(let i=1;i<points.length-1;i++) {
    painter.glow(points[i][0],points[i][1],4+width,colors[0],.10*brightness);
  }
}

export function draw(painter, time, options) {
  if (time < .04 || time >= .20) return;
  const style = styles[options.style];
  const colors = [style.rim,style.core,'#ffffff'].map(hex);
  const residual = time >= .08;
  const raw = geometry[options.motion][residual ? 1 : 0];
  const age = (time-(residual?.08:.04))*50;
  const random = new Rng(options.seed+options.style*137);
  const strength = Math.max(.1,1-Math.max(0,age-1)/5);
  const branches = options.style===1 ? 3 : 2;
  for (let branch=0;branch<branches;branch++) {
    // Unequal lives and lengths avoid a uniformly dotted outline during dissolution.
    const life = residual ? [6,3,4][branch] : 2;
    if(age>=life) continue;
    const fraction = residual ? [.38,.75,.14][branch] : [.31,.73,.49][branch];
    const {start,tx,ty} = basis(raw,fraction);
    const nx = ty, ny = -tx; // outside of the clockwise blade sweep
    const reach = (residual ? [23,13,17][branch] : [29,21,24][branch]) * (options.style===4?1.16:1);
    const spread = (residual ? 4 : Math.min(9,start[2]*.34))*(branch===1?-0.65:1);
    const drift = residual ? Math.max(0,age-1)*1.3 : age*.6;
    const local = [[-5,0],[reach*.26,spread*.26],[reach*.38,spread+1],
                   [reach*.57,spread*.20],[reach*.69,spread*.71],[reach,spread*.17]];
    let points = local.map(([along,normal],i)=>[
      start[0]+tx*(along+drift)+nx*(normal+(i>0&&i<5?random.range(-.8,.8):0)),
      start[1]+ty*(along+drift)+ny*normal]);
    if(residual && age>=2) {
      const begin = Math.min(4,Math.floor((age-1)*.9));
      points=points.slice(begin);
    }
    const width = (residual ? 1.5 : options.style===4 ? 4.2 : 3.2)*strength;
    electricBlade(painter,points,width,colors,strength);
    if(options.style===1 && age<2) {
      const fork = [points[2], [points[2][0]+tx*7-nx*5,points[2][1]+ty*7-ny*5],
                     [points[2][0]+tx*13-nx*3,points[2][1]+ty*13-ny*3]];
      electricBlade(painter,fork,width*.45,colors,strength);
    }
  }
  if(options.style===2 && age<3) {
    const from=residual?.25:.13, to=residual?.93:.87;
    const points=raw.slice(Math.floor(raw.length*from),Math.floor(raw.length*to))
      .filter((_,i)=>i%2===0).map((p,i)=>[p[0]-(residual?3:4),p[1]-(residual?2:3)]);
    electricBlade(painter,points,residual?.8:1.2,colors,strength);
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
