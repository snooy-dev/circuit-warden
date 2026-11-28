// The white study supplies the envelope. Only conducting paths deposit color and light.
import { readFileSync, writeFileSync } from 'node:fs';
import { composite, createFrame, fit, painterFor, rng } from '../../.local-tools/pixelfx/src/core/index.js';

import { drawCurrent } from './warden-current-styles.mjs';
import { crackle, zigzag } from '../../.local-tools/pixelfx/src/fx/lightning/_lib.js';

const [motion, style = 'filaments'] = process.argv.slice(2);
const down = motion === 'down';
const width = 512, height = 448, area = width * height;
const masks = readFileSync(0);
if (masks.length !== 6 * area) throw new Error('Expected six 512x448 alpha masks');
const arcing = style === 'surge-arcs';
const flowing = style === 'surge' || arcing;
const sequence = flowing ? [0, 1, 2, 2, 3, 3, 4, 4, 5, 5] : [0, 1, 2, 3, 4, 5];
const output = Buffer.alloc(sequence.length * area * 4);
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

// A bright front runs down a stable conductor, leaving a wider cyan wake.
function surge(p, cuts, phase) {
  const head = .18 + .76*phase;
  for (let j=1; j<cuts.length; j++) {
    const u = j/(cuts.length-1);
    const behind = head-u;
    if (behind < -.035 || behind > .29) continue;
    const hot = behind < .075;
    const point = (k, lane) => {
      const [a,b] = cuts[k];
      const t = lane + .13*Math.sin(k*.8);
      return [a[0]+(b[0]-a[0])*t, a[1]+(b[1]-a[1])*t];
    };
    const a = point(j-1,.49), b = point(j,.49);
    p.glowLine(...a,...b,hot ? 10 : 5,colors[3],hot ? .65 : .16);
    p.line(...a,...b,hot ? colors[6] : colors[3]);
    if (hot) {
      p.circle(...b,2,colors[6]);
      if (j%3===0) p.line(...b,...point(Math.max(0,j-2),.87),colors[5]);
    }
  }
}

for (const [slot,index] of sequence.entries()) {
  if (index < 2) continue;
  const mask = masks.subarray(index*area, (index+1)*area);
  const frame = createFrame(width,height);
  const p = painterFor(frame).place(0,0);
  const tail = index >= 4;
  const cuts = sections(mask, tail);
  if (flowing || style === 'filaments') drawFilaments(p, cuts, index, tail);
  else drawCurrent(p, cuts, index, style, colors);
  if (flowing) {
    // Dim the resting paths so the moving charge remains visible at character scale.
    for (let i=0; i<area; i++) {
      const c = frame.color[i];
      frame.color[i] = (c & 0xff000000) | ((c >>> 1) & 0x007f7f7f);
      frame.light[i] = (frame.light[i] >>> 1) & 0x007f7f7f;
    }
    surge(p,cuts,(slot-(tail ? 6 : 2))/3);
  }
  const pixels = output.subarray(slot*area*4,(slot+1)*area*4);
  composite(frame,pixels,null);
  for (let i=0;i<area;i++) {
    pixels[i*4+3] = Math.round(pixels[i*4+3] * mask[i]/255 * [1,.9,.77,.36][index-2]);
  }
  if (arcing && cuts.length > 2) {
    // Root short-lived corona branches on the advancing pulse. Let their tips clear the blade.
    const arcFrame = createFrame(width,height);
    const brush = painterFor(arcFrame).place(0,0);
    const phase = slot - (tail ? 6 : 2);
    const random = rng(451, down ? 2 : 1, slot);
    const ramp = fit(['#0e3a74','#185899','#297dbc','#29b6d5','#5ce3f2','#9af9ff','#cbffff','#f1ffff'],8);
    const count = tail ? (phase < 2 ? 2 : 1) : (phase % 2 ? 3 : 2);
    for (let k=0; k<count; k++) {
      const u = Math.max(.05,Math.min(.95,.2+.21*phase+.15*(k-1)));
      const [inner,outer] = cuts[Math.round(u*(cuts.length-1))];
      const dx=outer[0]-inner[0], dy=outer[1]-inner[1], norm=Math.hypot(dx,dy)||1;
      const x=inner[0]+dx*.63, y=inner[1]+dy*.63;
      const reach = (tail ? 9-phase*1.5 : 14+k*2) * random.range(.8,1.1);
      const drift = random.range(-9,9);
      const ex=x+(reach*dx-drift*dy)/norm, ey=y+(reach*dy+drift*dx)/norm;
      const energy = tail ? .52-.10*phase : .91-.13*k;
      crackle(brush,zigzag(random,x,y,ex,ey,.31,.7),energy,ramp,.28);
      brush.glow(x,y,6,ramp[4],energy*.4);
    }
    // Composite the corona over the already-masked, fading conductor.
    arcFrame.color.forEach((c,i) => {
      if (!(c || arcFrame.light[i])) return;
      if (!c) arcFrame.color[i] = pixels.readUInt32LE(i*4);
    });
    const overlay = Buffer.alloc(area*4);
    composite(arcFrame,overlay,null);
    for (let i=0;i<area;i++)
      if (overlay[i*4+3]) pixels.writeUInt32LE(overlay.readUInt32LE(i*4),i*4);
  }
}
writeFileSync(1, output);
