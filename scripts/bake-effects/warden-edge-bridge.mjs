// Input is six full-size alpha masks in frame order. Output is straight RGBA.
import { readFileSync, writeFileSync } from 'node:fs';
import { blend, composite, createFrame, fit, painterFor, rng } from '../../.local-tools/pixelfx/src/core/index.js';
import { bowed, crackle, stroke, zigzag } from '../../.local-tools/pixelfx/src/fx/lightning/_lib.js';

const [motion, style] = process.argv.slice(2);
const width = 512, height = 448, area = width * height;
const masks = readFileSync(0);
if (masks.length !== 6 * area) throw new Error('Expected six 512x448 alpha masks');
const rgba = Buffer.alloc(6 * area * 4);
const colors = fit(['#082952','#124d99','#197ed1','#12adcb','#38dbea','#86f8fa','#c8fffb','#f4ffff'], 8);
// Endpoints land on two conductive edges. The bridge crosses the dark gap between them.
const down = motion === 'down';
const contacts = down
  ? [[23,86,90,101,12], [30,98,77,111,7], [17,68,28,89,4]]
  : [[61,21,84,64,-12], [82,28,99,59,-8], [42,37,71,31,-4]];
const edgeContacts = down
  ? [[41,134,68,140,8], [69,136,91,120,7], [17,58,21,79,4]]
  : [[112,32,124,54,-9], [122,52,105,67,-8], [64,32,81,26,4]];

for (let index = 2; index < 6; index++) {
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
      frame.color[i] = (blend(colors, value) & 0xffffff) | (Math.round(alpha*power) << 24);
    }
  }
  const p = painterFor(frame).place(left, top);
  const r = rng(317, down ? 2 : 1, index);
  if (index < 5) {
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
  composite(frame, rgba.subarray(index*area*4, (index+1)*area*4), null);
}
writeFileSync(1, rgba);
