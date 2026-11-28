// 워든 검 적중과 피격 시트를 굽는다. node scripts/bake-effects/warden-impact.mjs
import assert from 'node:assert/strict';
import { mkdirSync, writeFileSync } from 'node:fs';
import { composite, createFrame, ease, hex, painterFor, Rng } from '../../.local-tools/pixelfx/src/core/index.js';
import { encodePNG } from '../../.local-tools/pixelfx/tools/lib/png.mjs';

const out = new URL('../../assets/warden-fx/', import.meta.url);
const size = 96;
const pivot = size / 2;
const blade = ['#145099', '#178bbf', '#43c9e4', '#9cebf7', '#ecffff', '#ffffff'].map(hex);
const body = ['#243575', '#4556b0', '#5a80d6', '#91b3f9', '#d9e8ff', '#f7f8ff'].map(hex);
const opacity = (color, alpha) => (color & 0xffffff) | (Math.round(255 * alpha) << 24);

function channel(p, points, ramp, alpha, stroke, hot) {
  if (stroke > 1) {
    for (let i = 1; i < points.length; i++) {
      const [x0, y0] = points[i - 1];
      const [x1, y1] = points[i];
      p.beam(x0, y0, x1, y1, stroke, opacity(ramp[hot ? 2 : 1], alpha * .92));
    }
  }
  p.polyline(points, opacity(ramp[hot ? 5 : 3], alpha));
}

function makeSparks(seed, count, axis, cone, minReach, maxReach, originSpread) {
  const random = new Rng(seed);
  return Array.from({ length: count }, (_, i) => {
    const angle = axis + cone * ((i + random.range(.15, .85)) * 2 / count - 1);
    return {
      dx: Math.cos(angle),
      dy: Math.sin(angle),
      x: random.range(-3, 3),
      y: random.range(-originSpread, originSpread),
      reach: random.range(minReach, maxReach),
      start: random.range(.15, 1.45),
      life: random.range(4.4, 7.1),
      length: random.range(2.5, 6),
    };
  });
}

function drawSparks(p, index, sparks, palette) {
  for (const { x, y, dx, dy, reach, start, life, length } of sparks) {
    const age = (index - start) / life;
    if (age < 0 || age >= 1) continue;
    const move = 5 + ease.outCubic(age) * reach;
    const headX = x + dx * move;
    const headY = y + dy * move + 3 * age * age;
    const tail = length * (1 - age);
    const alpha = (1 - age) ** 1.4;
    if (age < .57) p.line(headX - dx * tail, headY - dy * tail, headX, headY,
      opacity(palette[2], alpha));
    p.blend(headX, headY, palette[age < .35 ? 4 : 2], alpha);
  }
}

const hitBranches = [
  [[-8, 0], [0, 0], [7, -4], [14, -2], [22, -7], [29, -5], [37, -10]],
  [[0, 0], [6, 3], [11, 3], [15, 9], [25, 8], [31, 15]],
  [[4, -2], [7, -10], [13, -13], [16, -20], [22, -21]],
  [[14, -2], [17, -10], [23, -12], [24, -16]],
  [[15, 9], [16, 14], [22, 17]],
  [[0, 0], [-4, 6], [-10, 5], [-15, 11]],
];
const hitSparks = makeSparks(67, 12, -.12, 1.16, 20, 33, 3);
const hitReturn = makeSparks(11, 3, Math.PI, .88, 12, 20, 1);

function hit(p, index) {
  if (index < 5) {
    const scale = [.61, .96, 1.03, 1.07, 1.11][index];
    const alpha = [1, .96, .76, .42, .23][index];
    p.glow(4, -1, 18, blade[2], alpha * .3);
    for (const [arm, line] of hitBranches.entries()) {
      // 중심에서 떨어져 나간 갈래는 끝쪽 두세 마디만 남는다.
      const tailStart = index < 2 ? 0 : Math.min(index - 1, line.length - 2);
      const points = line.slice(tailStart).map(([x, y], i) => [
        x * scale,
        y * scale + (i % 2 ? index % 2 * 1.6 : 0),
      ]);
      const stroke = arm === 0 ? Math.max(1, 4.1 - index) : index < 3 && arm < 3 ? 2.25 : 1;
      channel(p, points, blade, alpha * (arm < 3 ? 1 : .82), stroke, index < 2 && arm < 3);
    }
    if (index < 2) {
      p.poly([[-5, 0], [0, -4], [9, -2], [4, 3], [0, 4]], blade[3]);
      p.poly([[-3, 0], [0, -2], [6, -1], [2, 2], [0, 2]], blade[5]);
    }
  }
  drawSparks(p, index, hitSparks, blade);
  drawSparks(p, index, hitReturn, blade);
}

const breaks = [
  { line: [[-11, 9], [-18, 3], [-20, -6], [-14, -9], [-18, -17], [-10, -26], [-9, -35]], drift: [-8, -4] },
  { line: [[17, -32], [22, -25], [18, -17], [23, -11], [17, -5], [22, 4]], drift: [9, -5] },
  { line: [[-12, 30], [-9, 22], [-15, 16], [-8, 12], [-6, 5], [0, 0]], drift: [-12, 6] },
  { line: [[28, 21], [19, 21], [16, 25], [7, 22], [4, 28], [-4, 29]], drift: [7, 6] },
  { line: [[-15, -12], [-7, -10], [-5, -3], [0, 0], [7, -2], [11, 5]], drift: [-1, -2] },
  { line: [[18, -17], [12, -15], [9, -8], [4, -10]], drift: [4, -7] },
  { line: [[21, 5], [17, 7], [20, 13], [15, 18]], drift: [11, 7] },
];
const hurtUp = makeSparks(301, 7, -Math.PI / 2, 1.34, 16, 28, 10);
const hurtDown = makeSparks(19, 6, Math.PI / 2, 1.28, 15, 28, 9);

function hurt(p, index) {
  if (index < 7) {
    const recoil = ease.outQuad(index / 7);
    const alpha = [1, 1, .81, .59, .41, .23, .13][index];
    p.glow(0, 0, 20, body[2], alpha * .23);
    for (const [arm, { line, drift }] of breaks.entries()) {
      const points = line.map(([x, y], i) => [
        x + drift[0] * recoil + (i % 2 ? index % 2 * 2 : 0),
        y + drift[1] * recoil,
      ]);
      const hot = index < 2 && arm < 5;
      const stroke = index < 3 && arm < 4 ? 3 : index < 5 && arm < 4 ? 1.6 : 1;
      if (index < 2) channel(p, points, body, alpha, stroke, hot);
      else {
        channel(p, points.slice(0, index < 5 ? 3 : 2), body, alpha, stroke, hot);
        if (index < 5 && points.length >= 5) {
          channel(p, points.slice(-2), body, alpha * .71, 1, false);
        }
      }
    }
    if (index === 0) {
      p.line(-4, -1, 3, 1, body[4]);
      p.line(-1, -3, 1, 3, body[4]);
      p.px(0, 0, body[5]);
    }
  }
  drawSparks(p, index, hurtUp, body);
  drawSparks(p, index, hurtDown, body);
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
