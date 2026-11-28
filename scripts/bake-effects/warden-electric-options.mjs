// Source blade material is split and advected using pixelfx translucent pixels and additive light.
// MIT License, Copyright (c) 2026 Hugo Duprez, https://www.spritefusion.com/pixel-art-vfx/lightning
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { createFrame, painterFor, composite, hex } from '../../.local-tools/pixelfx/src/core/index.js';
import { encodePNG } from '../../.local-tools/pixelfx/tools/lib/png.mjs';

export const styles = [
  { id: '01-filament', name: '전류 칼날', description: '넓은 검광이 세 갈래 전류로 벌어지며 소멸', core: '#dcffff', rim: '#00c3ed' },
  { id: '02-fork', name: '갈래 방전', description: '검광 내부의 촘촘한 균열이 여러 가닥으로 분리', core: '#bcffff', rim: '#007bdb' },
  { id: '03-echo', name: '이중 잔광', description: '검광의 두꺼운 결이 길이가 다른 잔광으로 분리', core: '#dcffff', rim: '#0091e5' },
  { id: '04-pulse', name: '찢긴 전류', description: '깊고 불규칙한 균열에서 전류 조각이 흩어짐', core: '#bdfcfd', rim: '#00c3ed' },
  { id: '05-surge', name: '순간 과전류', description: '넓은 백색 면이 굵은 전류 가닥으로 수축', core: '#ffffff', rim: '#00abea' },
];

export const meta = {
  name: 'Warden electric blade discharge', size: [256, 224], origin: [0, 0],
  desc: 'The blade itself opens into current filaments; its own fragments drift along the swing and fade.',
  tags: ['electric', 'melee', 'directional', 'one-shot'],
  duration: .22, loop: false, fps: 50, bg: 'dark',
  options: { style: 0, motion: 'ground', seed: 31 },
};

// Every visible current is made from the original blade pixels, including the late fragments.
const material = JSON.parse(readFileSync(new URL('../../art/warden/electric-sprite-options/blade-material.json', import.meta.url)));
const fract = x => x-Math.floor(x);
const noise = n => fract(Math.sin(n*127.1+311.7)*43758.5453);
function jagged(u, seed) {
  const v=u*8, i=Math.floor(v), f=fract(v);
  return ((1-f)*noise(i+seed)+f*noise(i+1+seed)-.5)*2;
}

export function draw(painter, time, options) {
  if(time<.04 || time>=.20) return;
  const style=styles[options.style], stage=Math.min(7,Math.floor((time-.04)*50+1e-6));
  const rim=hex(style.rim), core=hex(style.core), white=hex('#ffffff');
  const opening=[0,.65,1.45,2.25,2.9,3.3,3.7,4.1][stage];
  const cleared=[0,0,.09,.24,.42,.57,.71,.83][stage];
  const crackCount=options.style===1?3:2;
  for(const [x,y,alpha,u,d,angle] of material[options.motion]) {
    const seams=[];
    let nearest=100;
    for(let crack=0;crack<crackCount;crack++) {
      const baseline=crackCount===3 ? -8+crack*7 : -5+crack*9;
      const bend=jagged(u,options.seed+options.style*17+crack*29)*(options.style===3?5:3.6);
      const seam=baseline+bend;
      seams.push(seam);
      // The two cracks start at different places and taper into unbroken luminous material.
      const begin=crack===0?.03:.22;
      const envelope=Math.min(1,Math.max(0,(u-begin)*9))*Math.min(1,(1.08-u)*6);
      const width=opening*envelope*(.75+.45*noise(crack*23+options.style));
      nearest=Math.min(nearest,Math.abs(d-seam)-width);
    }
    if(nearest<0) continue;
    const lane=seams.filter(s=>d>s).length;
    const variation=noise(lane*13+options.seed);
    const start=cleared+(variation-.5)*Math.max(0,stage-1)*.065;
    if(u<start || u>1-Math.max(0,stage-4)*.025) continue;
    if(stage>=3) {
      const split=.32+noise(lane*7+19)*.43;
      const splitWidth=(stage-2)*.025*(options.style===3?1.5:1);
      if(Math.abs(u-split)<splitWidth) continue;
    }
    const detach=Math.max(0,stage-1);
    const middle=lane===0 ? seams[0]-4 : lane===seams.length ? seams.at(-1)+4 : (seams[lane-1]+seams[lane])/2;
    const contraction=[1,1,.92,.74,.52,.34,.23,.14][stage];
    const kink=jagged(u,options.seed+lane*37+5)*Math.max(0,stage-2)*.7;
    const spread=detach*.34*(lane-1)-(d-middle)*(1-contraction)+kink;
    const advance=detach*(.65+variation*.65);
    const xx=x+Math.cos(angle)*spread-Math.sin(angle)*advance;
    const yy=y+Math.sin(angle)*spread+Math.cos(angle)*advance;
    const color=stage>=6 || (stage>0 && nearest<.65) || alpha<110 ? rim : (nearest<1.25 && stage>0) || stage>=4 ? core : white;
    const opacity=(alpha/255)*[1,1,.98,.94,.86,.75,.55,.30][stage];
    painter.blend(xx,yy,color,opacity);
    if(stage<4 && alpha>180 && x%5===0 && y%5===0) painter.glow(xx,yy,3,rim,.08);
  }
}

export function renderMaterial() {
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
      writeFileSync(new URL(motion+'-material.png',folder),encodePNG(width,224,sheet));
    }
  }
  writeFileSync(new URL('styles.json',root),JSON.stringify(styles,null,2)+'\n');
}

if (process.argv[1] === fileURLToPath(import.meta.url)) renderMaterial();
