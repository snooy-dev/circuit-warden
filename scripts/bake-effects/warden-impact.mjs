// 워든 검 적중과 피격 시트를 굽는다. node scripts/bake-effects/warden-impact.mjs
import assert from 'node:assert/strict';
import { mkdirSync, writeFileSync } from 'node:fs';
import { composite, createFrame, ease, hex, painterFor, Rng } from '../../.local-tools/pixelfx/src/core/index.js';
import { encodePNG } from '../../.local-tools/pixelfx/tools/lib/png.mjs';

const out = new URL('../../assets/warden-fx/', import.meta.url);
const size = 96;
const pivot = size / 2;
const cold = ['#075197', '#008de5', '#00c3ed', '#52efff', '#dcffff', '#ffffff'].map(hex);
const warm = ['#691e4b', '#a92953', '#ef4367', '#ff7881', '#ffd2be', '#fff8ec'].map(hex);

// 접점을 중심으로 향하는 짧은 쐐기와 바깥으로 움직이는 빛 파편을 그린다.
function wedge(p, x, y, angle, length, width, edge, core) {
  const dx = Math.cos(angle);
  const dy = Math.sin(angle);
  const silhouette = (end, w) => [[x - dx, y - dy], [x + dx * length * .24 - dy * w, y + dy * length * .24 + dx * w],
    [x + dx * end, y + dy * end], [x + dx * length * .24 + dy * w, y + dy * length * .24 - dx * w]];
  p.poly(silhouette(length, width), edge);
  p.poly(silhouette(length * .77, width * .58), core);
}

function castFragments(seed, count, spread, minSpeed, maxSpeed, axis) {
  const random = new Rng(seed);
  return Array.from({ length: count }, (_, i) => ({
    angle: axis + spread * ((i + random.range(.1, .9)) / count * 2 - 1),
    reach: random.range(minSpeed, maxSpeed),
    starts: random.range(.1, 1.4),
    ends: random.range(4.7, 8.7),
    length: random.range(3, 9),
    width: random.range(.6, 1.8),
  }));
}

function drawFragments(p, index, fragments, ramp, origin = 0) {
  for (const { angle, reach, starts, ends, length, width } of fragments) {
    const life = (index - starts) / (ends - starts);
    if (life < 0 || life >= 1) continue;
    const distance = 6 + ease.outCubic(life) * reach;
    const x = origin + Math.cos(angle) * distance;
    const y = Math.sin(angle) * distance + life * life * 3;
    const streak = Math.max(2, length * (1 - life));
    const color = ramp[life < .38 ? 4 : life < .65 ? 3 : 2];
    const tail = ramp[life < .57 ? 2 : 1];
    if (life < .67) wedge(p, x, y, angle + Math.PI, streak, width * (1 - life / 2), tail, color);
    p.blend(x, y, color, 1 - life * life);
    p.glow(x, y, 4, color, .17 * (1 - life));
  }
}

const hitRays = [[-.12, 32, 3.4], [-.67, 22, 2.3], [-1.44, 21, 2.2], [1.07, 17, 2.6],
  [2.28, 19, 2], [3.15, 21, 2.6], [-2.45, 13, 1.5]];
const hitFragments = castFragments(67, 13, 1.27, 17, 34, -.12);
const hitBackFragments = castFragments(11, 4, .76, 10, 23, Math.PI);

function hit(p, index) {
  drawFragments(p, index, hitFragments, cold);
  drawFragments(p, index, hitBackFragments, cold);
  if (index >= 4) return;
  const lengthScale = [1, 1.18, 1.1, .98][index];
  const widthScale = [1, .8, .53, .33][index];
  for (const [angle, length, width] of hitRays) {
    if ((index === 2 && length < 19) || (index === 3 && length < 21)) continue;
    const shift = [0, 2, 7, 17][index];
    wedge(p, Math.cos(angle) * shift, Math.sin(angle) * shift, angle,
      length * lengthScale - shift, width * widthScale, cold[index < 2 ? 2 : 1], cold[5 - index]);
  }
  p.glow(2, 0, 23, cold[3], [.51, .32, .16, .07][index]);
  if (index < 2) {
    p.poly([[-11, 0], [-2, -6], [13, -1], [1, 6]], cold[4]);
    p.poly([[-7, 0], [0, -4], [10, -1], [1, 4]], cold[5]);
    wedge(p, 14 + index * 3, -10, -.34, 19, 1.15, cold[1], cold[4]);
    wedge(p, 11 + index * 3, 8, .25, 17, .95, cold[1], cold[3]);
  }
}

const cracks = [
  [[-29, -25], [-16, -22], [-19, -15], [-6, -12], [-2, -4]],
  [[-36, -3], [-23, -9], [-21, -4], [-9, -7], [-1, -1]],
  [[-29, 23], [-17, 17], [-20, 11], [-9, 11], [-2, 3]],
  [[23, -27], [10, -22], [16, -16], [6, -11], [3, -4]],
  [[27, 25], [14, 19], [19, 14], [10, 9], [5, 3]],
];
const hurtFragments = castFragments(301, 11, 2.64, 16, 33, -.08);
const hurtBackFragments = castFragments(19, 4, .6, 13, 25, Math.PI);

function hurt(p, index) {
  const recoil = Math.min(index * 1.7, 7);
  drawFragments(p, index, hurtFragments, warm, recoil);
  drawFragments(p, index, hurtBackFragments, warm, recoil);
  if (index >= 6) return;
  const expand = [1, 1.13, 1.16, 1.19, 1.24, 1.29][index];
  for (const [i, crack] of cracks.entries()) {
    if (index >= 4 && (i + index) % 3 === 0) continue;
    const project = ([x, y]) => [x * expand + recoil, y * expand];
    const points = crack.map(project);
    const arm = index < 3 ? points : points.slice(0, 3);
    if (index < 3) {
      p.polyline(arm.map(([x, y]) => [x, y + 1]), warm[index < 2 ? 1 : 0]);
      p.polyline(arm.map(([x, y]) => [x + 1, y]), warm[index < 2 ? 2 : 1]);
    }
    p.polyline(arm, warm[[4, 4, 3, 3, 2, 1][index]]);
    if (index < 2) {
      const [x, y] = crack[2];
      const fork = [[x, y], [x * 1.04, y + (y < 0 ? -6 : 6)], [x * 1.18 + 2, y + (y < 0 ? -12 : 11)]];
      p.polyline(fork.map(project), warm[2]);
      const [[x0, y0], [x1, y1]] = points.slice(3);
      p.beam(x0, y0, x1, y1, 3.5 - index * .5, warm[3]);
      p.polyline(points.slice(1), warm[5]);
    }
  }
  if (index < 3) {
    const scale = [1, 1.21, .88][index];
    const burst = [[-11, -7], [-5, -5], [-4, -13], [2, -6], [10, -13], [7, -3],
      [13, 1], [6, 3], [10, 9], [2, 6], [-2, 12], [-5, 6], [-11, 7], [-7, 1]];
    p.poly(burst.map(([x, y]) => [x * scale + recoil, y * scale]), warm[2]);
    p.poly(burst.map(([x, y]) => [x * scale * .72 + recoil, y * scale * .72]), warm[index ? 4 : 5]);
    p.poly([[-5 + recoil, 0], [recoil, -3], [6 + recoil, -1], [1 + recoil, 4]], warm[5]);
  }
  p.glow(recoil, 0, 28, warm[3], [.55, .38, .23, .12, .06, .025][index]);
}

function bake(name, count, draw) {
  const sheet = new Uint8Array(size * count * size * 4);
  for (let index = 0; index < count; index++) {
    const frame = createFrame(size, size);
    draw(painterFor(frame).place(pivot, pivot), index);
    const rgba = composite(frame, new Uint8ClampedArray(size * size * 4), null);
    const alphaAt = (x, y) => rgba[(y * size + x) * 4 + 3];
    if (index === 0) assert.equal(alphaAt(pivot, pivot), 255);
    if (index === count - 1) assert(rgba.every((channel, i) => i % 4 !== 3 || channel < 32));
    for (let pixel = 0; pixel < size; pixel++) {
      assert(!alphaAt(pixel, 0) && !alphaAt(pixel, size - 1), `${name} ${index} 상하 여백`);
      assert(!alphaAt(0, pixel) && !alphaAt(size - 1, pixel), `${name} ${index} 좌우 여백`);
    }
    for (let y = 0; y < size; y++) {
      sheet.set(rgba.subarray(y * size * 4, (y + 1) * size * 4), (y * size * count + index * size) * 4);
    }
  }
  writeFileSync(new URL(`${name}.png`, out), encodePNG(size * count, size, sheet));
}

mkdirSync(out, { recursive: true });
bake('hit', 9, hit);
bake('hurt', 10, hurt);
