// Paint current in local coordinates on the existing white study's coverage mask.
import { readFileSync } from 'node:fs';
import { composite, createFrame, hex, mix, painterFor } from '../../.local-tools/pixelfx/src/core/index.js';
import { encodePNG } from '../../.local-tools/pixelfx/tools/lib/png.mjs';

const [direction, step, w, h] = process.argv.slice(2);
const width = Number(w), height = Number(h), phase = Number(step);
const mask = readFileSync(0);
if (mask.length !== width * height) throw new Error('Unexpected blade mask dimensions');
const frame = createFrame(width, height);
const p = painterFor(frame).place(0, 0);
const tail = phase >= 4;
const last = phase === 5;
const side = [
  [[12,6],[49,15],[43,10],[79,25],[73,15],[105,31],[99,23],[122,41],[116,40],[123,49]],
  [[99,25],[120,42],[113,38],[124,51],[105,56],[111,49],[82,66],[88,58],[58,74],[35,79]],
  [[97,20],[78,28],[80,25],[65,31],[67,28],[45,37],[25,40]],
  [[65,31],[47,37],[50,34],[32,39],[20,40]],
];
const down = [
  [[120,47],[104,84],[111,76],[91,104],[94,92],[70,119],[73,108],[52,130],[43,126]],
  [[78,112],[60,134],[61,122],[41,130],[46,121],[26,115],[28,107],[16,94],[19,100],[11,65],[15,78],[15,54]],
  [[30,96],[22,78],[25,81],[19,61],[22,65],[21,43],[27,27]],
  [[21,60],[20,44],[22,49],[23,33],[26,24]],
];
const points = (direction === 'down' ? down : side)[phase - 2];
const indigo = hex('#12467b'), teal = hex('#169cbf'), ice = hex('#b9fff6');
const white = hex('#f5fff9'), cyan = hex('#54f4ff');
// A broad reflection travels under the angular arc. It reads at gameplay speed.
const flare = points[Math.floor(points.length * .65)];
for (let y = 0; y < height; y++) {
  for (let x = 0; x < width; x++) {
    const i = y * width + x, coverage = mask[i] / 255;
    // A strip of cool steel beside the lit lip gives the discharge room to read.
    const inside = mask[Math.max(0, y - 3) * width + Math.max(0, x - 2)] / 255;
    const heat = Math.max(0, 1 - Math.hypot((x - flare[0]) / 39, (y - flare[1]) / 28));
    const sweep = direction === 'down' ? (height - y) / height : x / width;
    const blade = mix(indigo, teal, .18 + .72 * inside);
    const reflection = coverage * inside * (tail ? .16 : .19 + .21*sweep);
    frame.color[i] = mix(blade, ice, Math.min(1, reflection + heat * .48));
  }
}
// Taper the ionised channel to a point, then put a short white leader inside it.
function ribbon(path, radius, color) {
  for (let i = 1; i < path.length; i++) {
    const [x,y] = path[i-1], [u,v] = path[i];
    const dx = u-x, dy = v-y, length = Math.hypot(dx, dy);
    const r = radius * Math.sin(Math.PI * (i-.5) / path.length);
    const nx = -dy / length * r, ny = dx / length * r;
    p.poly([[x+nx,y+ny],[u+nx,v+ny],[u-nx,v-ny],[x-nx,y-ny]], color);
  }
  p.polyline(path, color);
}
ribbon(points, tail ? 2.5 : 7, hex('#198cea'));
ribbon(points, tail ? 1.6 : 5, cyan);
ribbon(points, tail ? .8 : 3, last ? ice : white);
// The exit releases a pointed, forked streamer. Only its painted pixels may
// exceed the study mask; the main crescent keeps its original hollow centre.
const streamer = createFrame(width, height);
if (!tail) {
  const forks = direction === 'down'
    ? [[[91,104],[83,103],[86,98],[78,104]], [[41,130],[37,136],[34,131],[29,132]]]
    : [[[105,31],[92,32],[96,36],[82,30]], [[105,56],[100,65],[96,61],[85,67]]];
  ribbon(forks[phase-2], 2, white);
  if (phase === 3) {
    const prongs = direction === 'down'
      ? [[[15,78],[8,51],[13,56],[11,27],[20,65]], [[11,53],[5,43],[8,61]]]
      : [[[61,69],[28,78],[35,73],[8,85],[51,78]], [[34,77],[15,78],[27,81]]];
    const spark = painterFor(streamer).place(0, 0);
    for (const prong of prongs) spark.poly(prong, cyan);
    spark.polyline(prongs[0].slice(0,4), white);
  }
}
p.glow(...flare, tail ? 8 : 15, cyan, tail ? .19 : .62);
const rgba = new Uint8ClampedArray(width*height*4);
composite(frame, rgba, null);
for (let i = 0; i < mask.length; i++) {
  rgba[4*i+3] = Math.round(mask[i] * (last ? .42 : tail ? .78 : 1));
  if (streamer.color[i]) {
    const color = streamer.color[i];
    rgba[4*i] = color & 255;
    rgba[4*i+1] = (color >>> 8) & 255;
    rgba[4*i+2] = (color >>> 16) & 255;
    rgba[4*i+3] = 255;
  }
  if (!rgba[4*i+3]) rgba.fill(0, 4*i, 4*i+3);
}
process.stdout.write(encodePNG(width, height, rgba));
