// Input is six full-size alpha masks in frame order. Output is straight RGBA.
import { readFileSync, writeFileSync } from 'node:fs';
import { blend, composite, createFrame, fit, painterFor, rng } from '../../.local-tools/pixelfx/src/core/index.js';
import { bowed, crackle, stroke, zigzag } from '../../.local-tools/pixelfx/src/fx/lightning/_lib.js';

const [motion, style] = process.argv.slice(2);
const width = 512, height = 448, area = width * height;
const masks = readFileSync(0);
if (masks.length !== 6 * area) throw new Error('Expected six 512x448 alpha masks');
const flash = style === 'flash';
const sequence = flash ? [0,1,2,2,3,3,4,4,5,5] : [0,1,2,3,4,5];
const rgba = Buffer.alloc(sequence.length * area * 4);
const colors = fit(['#082952','#124d99','#197ed1','#12adcb','#38dbea','#86f8fa','#c8fffb','#f4ffff'], 8);
const hibit = style === 'hibit' || flash;
const surface = style === 'surface' || hibit;
const surfacePalette = hibit ? ['#143a70','#226fb0','#299ac8','#6ccee2'] : ['#0d3859','#14608a','#17899c','#43aeaf'];
const bladeColors = flash ? fit(['#185299','#178cca','#46daef','#acffff'], 4) : surface ? fit(surfacePalette, 4) : colors;
// Endpoints land on two conductive edges. The bridge crosses the dark gap between them.
const down = motion === 'down';
const contacts = down
  ? [[23,86,90,101,12], [30,98,77,111,7], [17,68,28,89,4]]
  : [[61,21,84,64,-12], [82,28,99,59,-8], [42,37,71,31,-4]];
const edgeContacts = down
  ? [[41,134,68,140,8], [69,136,91,120,7], [17,58,21,79,4]]
  : [[112,32,124,54,-9], [122,52,105,67,-8], [64,32,81,26,4]];

// Root each segment on the curved face. Branches reconnect or die within the band.
const surfacePaths = down ? [
  [[16,52],[22,88],[38,113],[61,127],[81,119],[100,94]],
  [[30,97],[42,115],[62,122],[78,117],[96,102]],
  [[20,39],[18,56],[22,73]],
] : [
  [[61,20],[89,28],[109,38],[117,49],[102,61],[75,71]],
  [[84,29],[104,37],[113,48],[101,58],[82,67],[64,73]],
  [[41,36],[58,33],[76,28]],
];

function drawSurface(p, random, index) {
  const path = surfacePaths[index-2];
  for (let j=1; j<path.length; j++) {
    const [x,y] = path[j];
    const bolt = zigzag(random, ...path[j-1], x, y, .21, .32);
    for (const wire of bolt.paths) {
      if (hibit && wire.w === 1) {
        for (let k=1; k<wire.pts.length; k++) {
          p.glowLine(...wire.pts[k-1], ...wire.pts[k], 4, colors[4], .34);
        }
      }
      p.polyline(wire.pts, colors[wire.w < 1 || j === 1 ? 5 : 7]);
    }
    p.glow(x, y, 5, colors[4], .22);
  }
  if (index < 4) {
    const [x,y] = path[3];
    const fork = zigzag(random,x,y,x+(down ? -12 : -14),y+(down ? 4 : -6),.22,0);
    p.polyline(fork.paths[0].pts, colors[6]);
  }
}

function flashOnBlade(p, exposure, random) {
  const phase = exposure - 2;
  const energy = [1,.55,.94,.36,.57,.23,.10,0][phase];
  if (!energy) return;
  const path = surfacePaths[Math.min(2, Math.floor(phase/2))];
  const start = phase < 2 ? 0 : phase < 4 ? 2 : 0;
  const end = Math.min(path.length-1, start + (phase % 2 ? 1 : 3));
  for (let j=start; j<end; j++) {
    const [x,y] = path[j+1];
    const bolt = bowed(random,...path[j],x,y,2,.32,.55);
    crackle(p,bolt,energy,colors,.16);
    p.glowLine(...path[j],x,y,18,colors[2],energy*.52);
    p.glowLine(...path[j],x,y,6,colors[4],energy*.32);
  }
  const [x,y] = path[end];
  p.glow(x,y,25,colors[2],energy*.78);
  p.glow(x,y,9,colors[6],energy*.57);
}

for (let exposure = 2; exposure < sequence.length; exposure++) {
  const index = sequence[exposure];
  const frame = createFrame(width, height);
  const mask = masks.subarray(index * area, (index + 1) * area);
  let left = width, top = height;
  for (let i = 0; i < area; i++) {
    if (!mask[i]) continue;
    left = Math.min(left, i % width);
    top = Math.min(top, Math.floor(i / width));
  }
  const tail = index >= 4;
  const power = [1, .88, .69, .33][index - 2];
  const edge = style === 'edge-plus';
  const contact = (edge ? edgeContacts : contacts)[Math.min(index - 2, 2)];
  const [ax, ay, bx, by, bow] = contact;
  for (let y = top; y < height; y++) {
    for (let x = left; x < width; x++) {
      const i = y * width + x, alpha = mask[i];
      if (!alpha) continue;
      const distance = Math.hypot(x-left-bx, y-top-by);
      const hot = Math.max(0, 1-distance/(tail ? 13 : 42));
      const rim = Math.max(0, alpha - (mask[i - 3*width - 2] ?? 0))/255;
      const value = .10 + alpha/255 * (tail ? .28 : .43) + rim*.25 + hot*.38;
      // Surface ink gets the silhouette mask after drawing, so a wire can stay opaque.
      const inkAlpha = surface ? (tail ? 125 : hibit ? 224 : 182) : Math.round(alpha*power);
      const opacity = flash ? Math.round(alpha*power) : inkAlpha;
      frame.color[i] = (blend(bladeColors, value) & 0xffffff) | (opacity << 24);
    }
  }
  const p = painterFor(frame).place(left, top);
  const r = rng(317, down ? 2 : 1, index);
  if (flash) {
    flashOnBlade(p, exposure, rng(317, down ? 2 : 1, exposure));
  } else if (surface) {
    if (index < 5) drawSurface(p, r, index);
  } else if (index < 5) {
    const bolt = bowed(r, ax, ay, bx, by, bow, .31, .23);
    stroke(p, bolt, power, colors, tail ? .55 : .82, { light: .27 });
    p.glow(bx, by, tail ? 7 : 12, colors[5], .47*power);
    const points = bolt.paths[0].pts;
    const reach = tail ? 7 : 16;
    const offsets = edge
      ? (down ? [[-9,reach],[7,reach*.7]] : [[reach,-7],[reach*.8,8]])
      : (down ? [[-8,-reach],[6,-reach*.8]] : [[-reach,-6],[-reach*.65,8]]);
    for (const [n,[dx,dy]] of offsets.slice(0, tail ? 1 : 2).entries()) {
      const [x,y] = points[Math.floor(points.length * (.28 + .36*n))];
      crackle(p, zigzag(r,x,y,x+dx,y+dy,.28,.34), power*.84, colors, .25);
    }
  }
  const cell = rgba.subarray(exposure*area*4, (exposure+1)*area*4);
  composite(frame, cell, null);
  if (surface && !flash) {
    for (let i=0; i<area; i++) cell[4*i+3] = Math.round(cell[4*i+3]/255*mask[i]*power);
  }
  if (hibit) {
    // Keep the brightest visible sample so thin branches survive the logical pixel grid.
    for (let y=0; y<height; y+=2) for (let x=0; x<width; x+=2) {
      const i = 4*(y*width+x);
      const block = [i,i+4,i+4*width,i+4*width+4];
      const brightness = j => cell[j+3]*(cell[j]+2*cell[j+1]+cell[j+2]);
      const best = block.reduce((a,b) => brightness(b)>brightness(a) ? b : a);
      const ink = cell.readUInt32LE(best);
      for (const j of block) cell.writeUInt32LE(ink,j);
    }
  }
}
writeFileSync(1, rgba);
