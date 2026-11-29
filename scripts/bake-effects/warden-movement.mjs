// 워든의 이동 효과 시트를 굽는다. node scripts/bake-effects/warden-movement.mjs
import assert from 'node:assert/strict';
import { mkdirSync, writeFileSync } from 'node:fs';
import { composite, createFrame, ease, hex, painterFor, Rng } from '../../.local-tools/pixelfx/src/core/index.js';
import { encodePNG } from '../../.local-tools/pixelfx/tools/lib/png.mjs';

// 워든 원화와 같은 2×2 픽셀 격자로 내보낸다.
const width = 64;
const height = 48;
const pivot = [32, 36];
const scale = 2;
const frameMs = 25;
const current = ['#1a438c', '#237abd', '#40b2db', '#7be0ef', '#d9faff', '#f9ffff'].map(hex);
const opacity = (color, alpha) => (color & 0xffffff) | (Math.round(255 * alpha) << 24);

function trace(p, points, age, strong = false) {
  if (age >= 1) return;
  const fade = (1 - age) ** .78;
  if (strong && age < .55) {
    const edge = points.map(([x, y]) => [x, y + 1]);
    p.polyline(edge, opacity(current[age < .27 ? 2 : 1], fade * .85));
  }
  const color = strong
    ? current[age < .22 ? 5 : age < .56 ? 4 : 2]
    : current[age < .42 ? 3 : 1];
  p.polyline(points, opacity(color, fade));
}

function makeSparks(seed, count, { center, spread, height, travel, lifetime }) {
  const random = new Rng(seed);
  return Array.from({ length: count }, (_, index) => ({
    x: center[0] + random.range(-spread, spread),
    y: center[1] + random.range(-2, 2),
    start: index < 3 ? 0 : random.range(18, 62),
    drift: random.range(...travel) * (index % 2 ? -1 : 1),
    rise: random.range(...height),
    life: random.range(...lifetime),
  }));
}

function sparks(p, t, points, grounded = false) {
  for (const { x, y, start, drift, rise, life } of points) {
    const age = (t - start) / life;
    if (age < 0 || age >= 1) continue;
    const progress = ease.outQuad(age);
    const headX = x + drift * progress;
    const headY = y - rise * progress + (grounded ? rise * age ** 2 : 0);
    const tailX = headX - drift * .18 * (1 - age);
    const tailY = headY + rise * .15 * (1 - age);
    const alpha = 1 - age;
    if (age < .56) p.line(tailX, tailY, headX, headY, opacity(current[2], alpha));
    p.blend(headX, headY, current[age < .35 ? 4 : 2], alpha);
  }
}

const dashSparks = makeSparks(714, 10, {
  center: [-7, -17], spread: 11, height: [-6, 8], travel: [4, 9], lifetime: [85, 162],
});
const jumpSparks = makeSparks(67, 8, {
  center: [0, -2], spread: 7, height: [8, 21], travel: [4, 12], lifetime: [72, 121],
});
const landSparks = makeSparks(99, 11, {
  center: [0, -1], spread: 5, height: [4, 15], travel: [13, 24], lifetime: [96, 157],
});

const dashBranches = [
  { line: [[15, -22], [7, -24], [1, -19], [-5, -20], [-12, -15], [-18, -17], [-26, -12]], start: 0, life: 146 },
  { line: [[7, -24], [4, -29], [-3, -28], [-10, -32], [-17, -29], [-23, -30]], start: 25, life: 126 },
  { line: [[1, -19], [-3, -13], [-8, -14], [-14, -8], [-21, -8], [-26, -5]], start: 0, life: 127 },
  { line: [[-5, -20], [-7, -24], [-13, -24], [-19, -27]], start: 25, life: 93 },
  { line: [[-12, -15], [-15, -20], [-19, -21], [-24, -20]], start: 0, life: 95 },
  { line: [[-14, -8], [-17, -11], [-25, -10], [-28, -7]], start: 25, life: 95 },
];

function dash(p, t) {
  const flicker = Math.floor(t / frameMs) % 2;
  for (const [index, { line, start, life }] of dashBranches.entries()) {
    const age = (t - start) / life;
    if (age < 0 || age >= 1) continue;
    const breakAt = Math.floor(age * 3.3);
    const branch = line.slice(breakAt).map(([x, y]) => [
      x - age * 3 + (x > 0 ? (1 - age) * flicker * 4 : 0),
      y + ((x + y) % 2 ? flicker : -flicker) + age * (index === 1 ? -2 : 1),
    ]);
    if (branch.length > 1) trace(p, branch, index < 2 ? age : age + .17, index < 2);
  }
  if (t < 75) {
    p.glow(7 - t * .08, -22, 10, current[2], .22 * (1 - t / 75));
  }
  sparks(p, t, dashSparks);
}

function jump(p, t) {
  if (t < 106) {
    const age = t / 106;
    const lift = ease.outQuad(age) * 6;
    const flicker = Math.floor(t / frameMs) % 2;
    trace(p, [[-3, -lift], [-2, -5 - lift], [-5 + flicker, -8 - lift],
      [-4, -12 - lift], [-7, -15 - lift]].slice(age < .52 ? 0 : 2), age, true);
    trace(p, [[2, -lift * .45], [5, -4 - lift], [4, -7 - lift],
      [8 + flicker, -11 - lift]].slice(age < .47 ? 0 : 1), age, true);
    if (t < 65) {
      trace(p, [[-5 + flicker, -8 - lift], [-9, -9 - lift], [-11, -12 - lift]], age);
      trace(p, [[-12, 0], [-7, 1], [-4, -1], [1, 0], [4, -2], [9, -1]], t / 65, true);
      p.glow(-1, -3 - lift, 8, current[2], .24 * (1 - t / 65));
    }
  }
  sparks(p, t, jumpSparks);
}

const groundPaths = [
  [[0, 0], [-5, 1], [-10, -1], [-14, 0], [-18, -2], [-21, -1], [-25, -3]],
  [[0, 0], [4, -1], [10, 1], [14, -2], [17, -1], [21, -4], [24, -4]],
];

function land(p, t) {
  if (t < 147) {
    const age = t / 147;
    const reach = .48 + .71 * ease.outQuad(age);
    const flicker = Math.floor(t / frameMs) % 2;
    for (const line of groundPaths) {
      const points = line.map(([x, y], i) => [x * reach, y + (i % 2 ? flicker : 0)]);
      trace(p, points.slice(Math.floor(age * 4)), age, true);
      const [[forkX, forkY], [tipX]] = points.slice(3, 5);
      trace(p, [[forkX, forkY], [tipX + Math.sign(tipX), forkY - 4 - age * 2],
        [tipX + Math.sign(tipX) * 3, forkY - 6]], age);
    }
    if (t < 75) {
      trace(p, [[-9 * reach, 3], [-4, 4], [2, 3], [6, 4], [13 * reach, 2]], t / 75);
      p.glow(0, 0, 9, current[2], .3 * (1 - t / 75));
    }
  }
  sparks(p, t, landSparks, true);
}

function bake(name, count, draw) {
  const frame = createFrame(width, height);
  const painter = painterFor(frame).place(...pivot);
  const rgba = new Uint8ClampedArray(width * height * 4);
  const sheetWidth = width * scale * count;
  const sheet = new Uint8Array(sheetWidth * height * scale * 4);
  for (let index = 0; index < count; index++) {
    frame.color.fill(0);
    frame.light.fill(0);
    draw(painter, index * frameMs);
    composite(frame, rgba, null);
    let visible = false;
    for (let y = 0; y < height; y++) {
      for (let x = 0; x < width; x++) {
        const offset = (y * width + x) * 4;
        if (!rgba[offset + 3]) continue;
        visible = true;
        assert(x > 0 && x < width - 1 && y > 0 && y < height - 1, `${name} ${index + 1}: 여백 잘림`);
        for (let dy = 0; dy < scale; dy++) {
          for (let dx = 0; dx < scale; dx++) {
            const destination = ((y * scale + dy) * sheetWidth + (index * width + x) * scale + dx) * 4;
            sheet.set(rgba.subarray(offset, offset + 4), destination);
          }
        }
      }
    }
    if (index === 0) assert(visible, `${name}: 첫 프레임에서 효과 시작`);
    if (index === count - 1) assert(!visible, `${name}: 끝 프레임에서 완전히 소멸`);
  }

  const output = new URL('../../assets/warden-fx/', import.meta.url);
  mkdirSync(output, { recursive: true });
  writeFileSync(new URL(`${name}.png`, output), encodePNG(sheetWidth, height * scale, sheet));
}

// 대시는 build-warden-dash.py가 지상·공중의 앞/뒤 시트로 생성한다.
bake('jump', 9, jump);
bake('land', 10, land);
