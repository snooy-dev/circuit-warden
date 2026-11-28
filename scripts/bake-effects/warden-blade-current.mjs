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
  [[27,10],[52,15],[64,20],[62,16],[83,24],[80,18],[99,28],[95,22],[115,36],[120,42]],
  [[97,28],[111,36],[107,34],[121,47],[113,48],[117,52],[103,56],[106,57],[88,67],[62,76]],
  [[97,20],[78,28],[80,25],[65,31],[67,28],[45,37],[25,40]],
  [[65,31],[47,37],[50,34],[32,39],[20,40]],
];
const down = [
  [[115,57],[103,85],[105,75],[94,96],[94,89],[78,109],[80,101],[66,119],[56,124]],
  [[84,111],[67,128],[69,120],[52,130],[53,123],[35,119],[36,113],[24,104],[18,88],[19,93],[14,68]],
  [[30,96],[22,78],[25,81],[19,61],[22,65],[21,43],[27,27]],
  [[21,60],[20,44],[22,49],[23,33],[26,24]],
];
const points = (direction === 'down' ? down : side)[phase - 2];
const indigo = hex('#18569c'), teal = hex('#13b6cd'), ice = hex('#b9fff6');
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
    const reflection = coverage * inside * (tail ? .19 : .30 + .37*sweep);
    frame.color[i] = mix(blade, ice, Math.min(1, reflection + heat * .69));
  }
}
// Taper the ionised channel to a point, then put a short white leader inside it.
function discharge(path, radius) {
  for (let i = 1; i < path.length; i++) {
    const [x,y] = path[i-1], [u,v] = path[i];
    const dx = u-x, dy = v-y, length = Math.hypot(dx, dy);
    const r = radius * Math.sin(Math.PI * (i-.5) / path.length);
    const nx = -dy / length * r, ny = dx / length * r;
    p.poly([[x+nx,y+ny],[u+nx,v+ny],[u-nx,v-ny],[x-nx,y-ny]], cyan);
  }
  p.polyline(path, last ? ice : white);
  if (radius > 2) {
    const hot = path.slice(2, -2).map(([x,y]) => [x, y+1]);
    p.polyline(hot, white);
    const k = Math.floor(path.length * .65);
    const [x,y] = path[k];
    p.poly([path[k-1], [x+2,y-2], path[k+1], [x-1,y+2]], white);
  }
}
discharge(points, tail ? 1.2 : 2.9);
if (!tail) {
  const forks = direction === 'down'
    ? [[[94,96],[91,93],[87,101],[86,98],[78,106]], [[52,130],[47,133],[47,130],[38,128]]]
    : [[[99,28],[95,32],[87,29],[86,31],[78,28]], [[103,56],[99,62],[96,60],[84,65]]];
  discharge(forks[phase-2], 1.1);
}
p.glow(...flare, tail ? 8 : 15, cyan, tail ? .19 : .62);
const rgba = new Uint8ClampedArray(width*height*4);
composite(frame, rgba, null);
for (let i = 0; i < mask.length; i++) {
  rgba[4*i+3] = Math.round(mask[i] * (last ? .42 : tail ? .78 : 1));
  if (!rgba[4*i+3]) rgba.fill(0, 4*i, 4*i+3);
}
process.stdout.write(encodePNG(width, height, rgba));
