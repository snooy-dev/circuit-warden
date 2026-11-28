// Bolt subdivision and layered inking use pixelfx's Sprite Fusion lightning helpers.
// MIT License, Copyright (c) 2026 Hugo Duprez, https://www.spritefusion.com/pixel-art-vfx/lightning
import { mkdirSync, writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { createFrame, painterFor, composite, hex, Rng } from '../../.local-tools/pixelfx/src/core/index.js';
import { zigzag, stroke } from '../../.local-tools/pixelfx/src/fx/lightning/_lib.js';
import { encodePNG } from '../../.local-tools/pixelfx/tools/lib/png.mjs';

export const styles = [
  { id: '01-filament', name: '가는 전류', description: '얇은 청록 전류와 짧은 끝방전', branches: 3, reach: 10, width: .38, glow: .22, core: '#dcffff', rim: '#00c3ed' },
  { id: '02-fork', name: '갈래 방전', description: '청백색 검광에서 길게 갈라지는 방전', branches: 5, reach: 17, width: .52, glow: .25, core: '#a3fdfd', rim: '#007bdb' },
  { id: '03-echo', name: '이중 잔광', description: '푸른 후광과 평행하게 흐르는 두 전류', branches: 3, reach: 12, width: .4, glow: .2, core: '#dcffff', rim: '#0091e5' },
  { id: '04-pulse', name: '분절 전류', description: '칼날을 따라 이동하는 짧은 전류 마디', branches: 4, reach: 12, width: .46, glow: .2, core: '#a3fdfd', rim: '#00c3ed' },
  { id: '05-surge', name: '순간 과전류', description: '밝은 첫 섬광과 베기 끝으로 쏟아지는 불꽃', branches: 6, reach: 19, width: .55, glow: .3, core: '#ffffff', rim: '#00abea' },
];

export const meta = {
  name: 'Warden electric blade discharge', size: [256, 224], origin: [0, 0],
  desc: 'Cyan current follows the blade sweep and leaves short tangential sparks as the slash fades.',
  tags: ['electric', 'melee', 'directional', 'one-shot'],
  duration: .22, loop: false, fps: 50, bg: 'dark',
  options: { style: 0, motion: 'ground', seed: 31 },
};

// Paths follow the source blade from entry to exit. Downstrike goes right → feet → left.
const paths = {
  ground: [[127,94],[149,100],[169,109],[183,119],[179,128],[162,134],[138,136]],
  down: [[158,121],[157,145],[149,168],[135,183],[120,181],[108,167],[102,145],[103,127]],
};

function along(motion, u) {
  const points = paths[motion === 'down' ? 'down' : 'ground'];
  const position = Math.max(0, Math.min(.9999, u)) * (points.length - 1);
  const segment = Math.floor(position), fraction = position - segment;
  const [ax, ay] = points[segment], [bx, by] = points[segment + 1];
  const length = Math.hypot(bx - ax, by - ay);
  const ox = motion === 'air' ? 3.5 : 0, oy = motion === 'air' ? -1.5 : 0;
  return { x: ax + (bx - ax) * fraction + ox, y: ay + (by - ay) * fraction + oy,
    tx: (bx - ax) / length, ty: (by - ay) / length };
}

function bolt(painter, start, end, random, power, style, colors, forks = .3) {
  const shape = zigzag(random, start[0], start[1], end[0], end[1], .14, forks);
  stroke(painter, shape, power, colors, style.width, { light: style.glow });
}

export function draw(painter, time, options) {
  if (time < .04 || time >= meta.duration) return;
  const style = styles[options.style], motion = options.motion;
  const colors = ['#00193e','#002b64','#0050b1',style.rim,'#00daf2','#5bf7f9','#dcffff','#ffffff'].map(hex);
  const age = time - .04;
  const head = Math.min(1, .24 + age * (motion === 'down' ? 17 : 13));
  const power = Math.min(1, (.22 - time) / .09);
  const random = new Rng(options.seed + options.style * 137 + Math.floor(time * 25));

  // The luminous channel follows the arc. Its tail shortens as the head reaches the exit.
  const trailLength = time < .08 ? .5 : .18 * Math.max(0, (.16 - time) / .08);
  const tail = Math.max(0, head - trailLength);
  for (let strand = 0; strand < (options.style === 2 ? 2 : 1); strand++) {
    const points = [];
    for (let n = 0; n <= 16; n++) {
      const point = along(motion, tail + (head - tail) * n / 16);
      const offset = strand * 3 + random.range(-.8,.8);
      points.push([point.x - point.ty * offset, point.y + point.tx * offset]);
    }
    if (time >= .12) continue;
    if (options.style === 3) {
      for (let n = 0; n < 14; n += 5)
        stroke(painter, { paths: [{ pts: points.slice(n,n+4), w: 1 }] }, power, colors, style.width, { light: style.glow });
    } else {
      stroke(painter, { paths: [{ pts: points, w: 1 }] }, power, colors, style.width, { light: style.glow });
    }
  }

  // Discharges lean along the local blade tangent and out from the swept edge.
  for (let branch = 0; branch < style.branches; branch++) {
    if (time >= .12) continue;
    const u = Math.max(0, head - trailLength + branch * trailLength / style.branches);
    const point = along(motion,u);
    const reach = style.reach * random.range(.65,1.1) * power;
    const end = [point.x + point.tx * reach + point.ty * reach * .45,
                 point.y + point.ty * reach - point.tx * reach * .45];
    bolt(painter, [point.x,point.y], end, random, power, style, colors, options.style === 1 ? .9 : .25);
    if (options.style === 1) {
      const junction = [(point.x+end[0])*.5,(point.y+end[1])*.5];
      bolt(painter,junction,[end[0]+point.ty*5,end[1]-point.tx*5],random,power*.8,style,colors,0);
    }
  }

  // Persistent particles travel along their launch tangent instead of popping at random locations.
  for (let spark = 0; spark < (options.style === 4 ? 13 : 5); spark++) {
    const launch = .06 + (spark % 3) * .02, elapsed = time - launch;
    if (elapsed < 0 || elapsed > .10) continue;
    const origin = along(motion, Math.min(.99, .56 + (launch - .06) * 10 + (spark % 3) * .05));
    const seeded = new Rng(options.seed + spark * 59);
    const speed = seeded.range(75,155), spread = seeded.range(.1,.65);
    const vx = (origin.tx + origin.ty * spread) * speed;
    const vy = (origin.ty - origin.tx * spread) * speed;
    const x = origin.x + vx * elapsed, y = origin.y + vy * elapsed;
    const fade = (1 - elapsed / .1) * power;
    const streakLength = options.style === 4 ? .025 : .012;
    painter.line(x-vx*streakLength*fade,y-vy*streakLength*fade,x,y,colors[5],fade);
    painter.dot(x,y,colors[7],fade);
    painter.glow(x,y,3,colors[4],.15*fade);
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
