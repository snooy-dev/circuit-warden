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
const wind = ['#596975', '#93a7ae', '#cad6d4', '#f2f5e9'].map(hex);
const dust = ['#767681', '#a8a5a5', '#d8d1c2'].map(hex);
const opacity = (color, alpha) => (color & 0xffffff) | (Math.round(255 * alpha) << 24);

// 끝이 가늘고 중앙의 두께가 다른 바람 띠. 진행 곡선의 양쪽을 채운다.
function ribbon(p, from, bend, to, breadth, shade, alpha) {
  const positive = [];
  const negative = [];
  for (let i = 0; i <= 12; i++) {
    const t = i / 12;
    const s = 1 - t;
    const x = s * s * from[0] + 2 * s * t * bend[0] + t * t * to[0];
    const y = s * s * from[1] + 2 * s * t * bend[1] + t * t * to[1];
    const dx = s * (bend[0] - from[0]) + t * (to[0] - bend[0]);
    const dy = s * (bend[1] - from[1]) + t * (to[1] - bend[1]);
    const radius = breadth * Math.sin(Math.PI * t) * (0.4 + 0.6 * t);
    const length = Math.hypot(dx, dy) || 1;
    positive.push([x - dy * radius / length, y + dx * radius / length]);
    negative.push([x + dy * radius / length, y - dx * radius / length]);
  }
  p.poly(positive.concat(negative.reverse()), opacity(shade, alpha));
}

function makeDust(seed, count, mode) {
  const random = new Rng(seed);
  return Array.from({ length: count }, (_, index) => {
    const side = index % 2 ? -1 : 1;
    return {
      x: random.range(1, 5) * side + (mode === 'jump' ? -4 : 0),
      y: -random.range(.4, 1.4),
      travel: random.range(6, mode === 'land' ? 24 : 15) * side,
      lift: random.range(2, mode === 'land' ? 6 : 8),
      radius: random.range(1.25, mode === 'land' ? 3.5 : 2.8),
      start: index < 3 ? 0 : random.range(0, 42),
      life: random.range(95, mode === 'land' ? 182 : 155),
    };
  });
}

const takeoffDust = makeDust(67, 10, 'jump');
const landingDust = makeDust(99, 15, 'land');

function drawDust(p, t, clouds, strength) {
  for (const { x, y, travel, lift, radius, start, life } of clouds) {
    const age = (t - start) / life;
    if (age < 0 || age >= 1) continue;
    const progress = ease.outQuad(age);
    const cx = x + travel * progress;
    const cy = y - lift * progress;
    const size = radius * (.7 + progress * .7);
    const alpha = strength * (1 - age) * Math.min(1, .55 + age * 5);
    p.disc(cx, cy, size, (distance, angle) => {
      if (distance > .8) return dust[0];
      return Math.sin(angle) < -.2 ? dust[2] : dust[1];
    }, distance => alpha * (distance > .82 ? .55 : 1));
  }
}

const dashStreaks = [
  { start: 0, y: -24, shift: 3, stretch: 20, arch: -4.2, width: 2.9, life: 148 },
  { start: 0, y: -15, shift: -9, stretch: 23, arch: 5, width: 3.1, life: 176 },
  { start: 25, y: -8, shift: -3, stretch: 16, arch: -2.8, width: 1.65, life: 158 },
  { start: 0, y: -29.5, shift: -9, stretch: 15, arch: -2.9, width: 1.8, life: 142 },
  { start: 52, y: -20, shift: 4, stretch: 15, arch: 1.3, width: 1.05, life: 169 },
];

function dash(p, t) {
  for (const { start, y, shift, stretch, arch, width, life } of dashStreaks) {
    const age = (t - start) / life;
    if (age < 0 || age >= 1) continue;
    const progress = ease.outQuad(age);
    const front = 16 + shift + 9 * progress - 11 * age ** 2;
    const back = Math.max(-31, front - stretch * (.99 + .96 * progress));
    const level = y + arch * age * .63;
    const under = age < .38 ? wind[1] : wind[0];
    const color = age < .32 ? wind[3] : wind[2];
    const strength = (1 - age) ** .65;
    const startCut = back + 3;
    const endCut = front - 2;
    ribbon(p, [back, level + 1], [front - 10, level + arch], [front, level - 1],
      width * (1 - age * .6), under, .8 * strength);
    ribbon(p, [startCut, level + .4], [front - 9, level + arch - .7], [endCut, level - 1.45],
      width * .58 * (1 - age * .6), color, strength);
  }
  if (t < 101) {
    const age = t / 101;
    const x = -19 - 7 * ease.outQuad(age);
    ribbon(p, [x - 4, -22], [x - 3, -17], [x + 9, -18 - 2 * age],
      1.8, wind[2], .74 * (1 - age));
    ribbon(p, [x - 2, -10], [x + 1, -8], [x + 9, -9], 1.2, wind[1], .74 * (1 - age));
  }
  for (let i = 0; i < 9; i++) {
    const age = (t - i * 6) / (161 + i * 5);
    if (age < .08 || age >= 1) continue;
    const x = 12 - (13 + i * 2.8) * ease.outQuad(age);
    const y = -6 - i * 2.7 + Math.sin(i * 2) * 3 + (i % 2 ? -3 : 3) * age;
    const length = (i % 3 + 2) * (1 - age * .7);
    p.line(x - length, y, x + .5, y - .4, opacity(wind[i % 3 + 1], .64 * (1 - age)));
  }
}

function jump(p, t) {
  drawDust(p, t, takeoffDust, .63);
  const age = t / 127;
  if (age < 1) {
    const progress = ease.outQuad(age);
    const fade = (1 - age) ** .75;
    const rise = progress * 9;
    const spread = progress * 8;
    // 발 아래 좁은 공기줄기가 양옆으로 풀리며 갈라진다.
    ribbon(p, [-14 - spread, -2], [-8 - spread, 1 - rise], [-4 - spread * .38, -12 - rise],
      3.5 * (1 - age * .58), wind[1], .87 * fade);
    ribbon(p, [-13 - spread, -2], [-8 - spread, -.6 - rise], [-4 - spread * .38, -11.5 - rise],
      2.15 * (1 - age * .68), age < .35 ? wind[3] : wind[2], fade);
    ribbon(p, [-3 + spread, -1], [4 + spread, 1 - rise * .66], [1 + spread * .5, -10 - rise],
      2.2 * (1 - age * .54), wind[2], .92 * fade);
    ribbon(p, [3 + spread, -1], [8 + spread, -1.2], [10 + spread, -4.5 - rise * .53],
      1.25 * (1 - age * .4), wind[1], .72 * fade);
  }
  for (let i = 0; i < 6; i++) {
    const progress = (t - i * 6) / (122 + i * 8);
    if (progress < 0 || progress >= 1) continue;
    const side = i % 2 ? 1 : -1;
    const x = -2 + side * (5 + i + 6 * progress);
    const y = -2 - (9 + i * .9) * ease.outQuad(progress);
    p.line(x, y, x - side * .7, y + (1.5 - progress), opacity(dust[2], .72 * (1 - progress)));
  }
}

function land(p, t) {
  drawDust(p, t, landingDust, .84);
  for (const side of [-1, 1]) {
    const age = (t + (side > 0 ? 8 : 0)) / 139;
    if (age >= 1) continue;
    const progress = ease.outQuad(age);
    const alpha = (1 - age) ** .74;
    const lip = 14 + 13 * progress;
    const heel = 4 + 11 * progress;
    const crown = -(side > 0 ? 6 : 7) - 4 * progress;
    // 낮은 먼지 가장자리가 바깥으로 밀리며 끝만 위로 말린다.
    ribbon(p, [side * heel, -.25], [side * (lip + 5), -.3], [side * (lip - 2), crown],
      4.4 * (1 - age * .68), dust[0], .95 * alpha);
    ribbon(p, [side * (heel + 1), -.4], [side * (lip + 4), -.85], [side * (lip - 2), crown],
      2.8 * (1 - age * .76), age < .26 ? wind[3] : dust[2], .98 * alpha);
    ribbon(p, [side * (lip - 3), -1], [side * (lip + 2), -1.3], [side * (lip + 3), crown * .64],
      1.5 * (1 - age * .45), dust[1], .8 * alpha);
  }
  if (t < 52) {
    const fade = 1 - t / 52;
    ribbon(p, [-12 - t * .08, -.1], [-1, -2.5], [13 + t * .08, -.1], 1.9, wind[3], .85 * fade);
  }
  for (let i = 0; i < 10; i++) {
    const age = (t - i * 3) / (130 + i * 4);
    if (age < 0 || age >= 1) continue;
    const side = i % 2 ? 1 : -1;
    const x = side * (6 + i * .7 + (8 + i * .95) * ease.outQuad(age));
    const y = -1 - (3.5 + i * .53) * 4 * age * (1 - age);
    p.line(x, y, x + side * (1 - age), y - .3, opacity(dust[i % 2 + 1], .74 * (1 - age)));
  }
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

bake('dash', 11, dash);
bake('jump', 9, jump);
bake('land', 10, land);
