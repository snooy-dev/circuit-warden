// The white study supplies the envelope. Only conducting paths deposit color and light.
import { readFileSync, writeFileSync } from 'node:fs';
import { composite, createFrame, fit, painterFor, rng } from '../../.local-tools/pixelfx/src/core/index.js';

import { drawCurrent } from './warden-current-styles.mjs';

const [motion, style = 'filaments'] = process.argv.slice(2);
const down = motion === 'down';
const width = 512, height = 448, area = width * height;
const masks = readFileSync(0);
if (masks.length !== 6 * area) throw new Error('Expected six 512x448 alpha masks');
const output = Buffer.alloc(6 * area * 4);
const colors = fit(['#104588','#176daa','#149dc9','#32d0e8','#70eff5','#b9fffb','#f1ffff'], 7);

// Across the crescent use radial sections. The detached remnant uses parallel sections.
function sections(mask, tail) {
  let left = width, top = height;
  for (let i = 0; i < area; i++) {
    if (!mask[i]) continue;
    left = Math.min(left, i % width);
    top = Math.min(top, Math.floor(i / width));
  }
  const result = [];
  const count = tail ? 20 : 37;
  for (let j = 0; j < count; j++) {
    const u = j / (count - 1);
    const angle = (down ? -39 + 255*u : -99 + 185*u) * Math.PI/180;
    let lo, hi;
    for (let r = 0; r < 168; r++) {
      let x = left + (down ? 61 : 9) + r*Math.cos(angle);
      let y = top + (down ? 56 : 47) + r*Math.sin(angle);
      if (tail) {
        x = left + (down ? r : 5 + 102*u);
        y = top + (down ? 7 + 102*u : r);
      }
      if (x < 0 || x >= width || y < 0 || y >= height) continue;
      if (mask[Math.round(y)*width + Math.round(x)] < 18) continue;
      lo ??= [x,y];
      hi = [x,y];
    }
    if (lo) result.push([lo,hi]);
  }
  return result;
}

function drawFilaments(p, cuts, index, tail) {
  const exposure = index % 2;
  const lanes = tail ? (exposure ? 1 : 2) : 5;
  for (let lane = 0; lane < lanes; lane++) {
    const random = rng(812, lane, down ? 2 : 1);
    let last;
    for (let j = 0; j < cuts.length; j++) {
      const [lo,hi] = cuts[j];
      const u = j / (cuts.length - 1);
      const band = Math.hypot(hi[0]-lo[0],hi[1]-lo[1]);
      const junction = Math.sin(j*.69 + lane*1.7 + exposure*.6);
      let fraction = (lane+.5)/lanes + .105*junction + random.range(-.095,.095);
      // Adjacent paths share a node, then split across the next few sections.
      if (!tail && (j + Math.floor(lane/2)*4) % 10 === 3)
        fraction = (2*Math.floor(lane/2)+1)/lanes;
      fraction = Math.max(.035,Math.min(.965,fraction));
      const x = lo[0] + fraction*(hi[0]-lo[0]), y = lo[1] + fraction*(hi[1]-lo[1]);
      const surge = Math.max(0,1-Math.abs(u-(exposure ? .71 : .46))/.32);
      const radius = Math.min(tail ? 1.45 : 2.65,band*(lane===2 ? .105 : .067));
      const nx = (hi[0]-lo[0])/(band||1)*radius, ny = (hi[1]-lo[1])/(band||1)*radius;
      if (last) {
        const [lx,ly,dx,dy] = last;
        const bright = (lane===2 || tail ? 4 : 2) + Math.round(surge*1.6);
        p.poly([[lx-dx,ly-dy],[x-nx,y-ny],[x+nx,y+ny],[lx+dx,ly+dy]],colors[bright]);
        p.glowLine(lx,ly,x,y,tail ? 4 : 7,colors[3],tail ? .09 : .22);
        if (lane===2 || (surge>.6 && lane%2===0)) {
          p.line(lx,ly,x,y,colors[Math.min(6,bright+1)]);
        }
      }
      last = [x,y,nx,ny];
    }
  }
}

for (let index = 2; index < 6; index++) {
  const mask = masks.subarray(index*area, (index+1)*area);
  const frame = createFrame(width,height);
  const p = painterFor(frame).place(0,0);
  const tail = index >= 4;
  const cuts = sections(mask, tail);
  if (style === 'filaments') drawFilaments(p, cuts, index, tail);
  else drawCurrent(p, cuts, index, style, colors);
  const pixels = output.subarray(index*area*4,(index+1)*area*4);
  composite(frame,pixels,null);
  for (let i=0;i<area;i++) {
    pixels[i*4+3] = Math.round(pixels[i*4+3] * mask[i]/255 * [1,.9,.77,.36][index-2]);
  }
}
writeFileSync(1, output);
