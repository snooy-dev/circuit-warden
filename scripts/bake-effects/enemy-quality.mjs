// Circuit Warden PSU 설비 전투 효과. PixelFX의 픽셀 화가, 시드 난수, 합성기를 사용한다.
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const toolkit = pathToFileURL(resolve(process.env.PIXELFX_DIR ??
  fileURLToPath(new URL('../../.local-tools/pixelfx/', import.meta.url))) + '/');
const { Rng, TAU, composite, createFrame, hex, painterFor } = await import(new URL('src/core/index.js', toolkit));
const { encodePNG } = await import(new URL('tools/lib/png.mjs', toolkit));
const output = new URL('../../assets/enemies/combat-quality/', import.meta.url);
const [ink, rust, copper, gold, amber, hot] = ['#302027', '#75443b', '#a95036', '#d8773f', '#f6b766', '#ffe4aa'].map(hex);
const [soot, dust, rim, silver] = ['#423835', '#88705e', '#aa8a73', '#dcc0a0'].map(hex);
const [airDark, air, airBright] = ['#586674', '#8c9a9c', '#d1cbc0'].map(hex);
const clamp = x => Math.max(0, Math.min(1, x));
const easeOut = x => 1 - (1 - clamp(x)) ** 3;

function glint(p, x, y, radius, power = 1) {
  p.glow(x, y, radius + 3, gold, .23 * power);
  p.line(x - radius, y, x + radius, y, amber, power);
  p.line(x, y - radius * .72, x, y + radius * .72, gold, power);
  p.dot(x, y, hot, power);
}

function crack(p, x, y, x2, y2, seed, alpha = 1, steps = 6, spread = 2.4) {
  const random = new Rng(seed);
  const points = [[x, y]];
  for (let i = 1; i < steps; i++) {
    const u = i / steps;
    points.push([x + (x2 - x) * u, y + (y2 - y) * u + random.range(-spread, spread)]);
  }
  points.push([x2, y2]);
  p.polyline(points.map(([a, b]) => [a, b + 1]), copper, alpha * .63);
  p.polyline(points, amber, alpha);
  for (const [a, b] of points.slice(1, -1)) p.glow(a, b, 4, gold, .08 * alpha);
}

function grit(p, t, { seed, count, reach, height, drift = 0, y = -1, sparks = false, weight = 1 }) {
  const random = new Rng(seed);
  for (let i = 0; i < count; i++) {
    const side = i % 2 ? 1 : -1;
    const life = random.range(.38, 1), launch = random.range(0, .12);
    const vx = random.range(.28, 1) * reach * side + drift;
    const loft = random.range(.16, 1) * height;
    const spin = random.range(-10, 10), offset = random.range(-7, 7), size = random.range(.75, 1.9) * weight;
    const age = (t + .08 - launch) / life;
    if (age <= 0 || age >= 1) continue;
    const x = offset + vx * easeOut(age), dy = y - 4 * loft * age * (1 - age);
    const a = 1 - age, angle = spin * age;
    if (sparks && i % 3 === 0) {
      p.line(x - Math.sign(vx) * (2.4 * a + 1), dy + 1, x, dy, gold, a);
      p.dot(x, dy, amber, a);
      p.glow(x, dy, 3, gold, a * .13);
    } else {
      p.line(x, dy, x + Math.cos(angle) * size, dy + Math.sin(angle) * size, rim, a);
      p.dot(x, dy + 1, soot, a * .8);
      if (weight > 1) p.line(x, dy + 1, x + Math.cos(angle) * size, dy + Math.sin(angle) * size + 1, dust, a);
    }
  }
}

function rollingDust(p, t, { seed, count, width, lift, drift = 0, origin = 0, opacity = .40 }) {
  const random = new Rng(seed);
  for (let i = 0; i < count; i++) {
    const age = t * random.range(.85, 1.35) + random.range(.03, .18);
    const side = i % 2 ? 1 : -1;
    const vx = random.range(.2, 1) * side * width + drift;
    const rise = random.range(.35, 1) * lift;
    const size = random.range(2.4, 6);
    if (age >= 1) continue;
    const x = origin + vx * easeOut(age), y = -size * .6 - rise * age;
    p.disc(x, y, size * (.65 + age * .7), (d, a) => Math.sin(a) < -.3 ? rim : dust,
      d => opacity * (1 - d * d) * Math.sin(Math.PI * age));
  }
}

function guide(p, left, right, t, style) {
  const end = style === 'lash' ? 6 : 4;
  const a = .70 + .20 * t;
  p.line(left + end, -2, right - end, -2, copper, a);
  p.line(left + end, -3, right - end, -3, gold, a * .45);
  for (const [x, dir] of [[left, 1], [right, -1]]) {
    p.polyline([[x, -end - 1], [x, -1], [x + dir * end, -1]], amber, a);
    p.line(x + dir * 2, -end - 1, x + dir * 2, -end - 5, gold, a * .7);
  }
  const spacing = style === 'landing' ? 13 : 10;
  for (let x = left + end + 2; x < right - end - 2; x += spacing) {
    const dir = x < 0 ? -1 : 1;
    p.line(x, -4, x + dir * 2, -6, gold, .40 + .30 * t);
  }
}

function metalDust(p, t, phase) {
  if (phase === 'windup') {
    const random = new Rng(61);
    for (let i = 0; i < 15; i++) {
      const offset = random.range(0, 1), reach = random.range(25, 40), height = random.range(4, 26);
      const u = (offset + t * (.32 + t * .32)) % 1;
      const x = -reach + u * 21, y = -height + Math.sin(u * Math.PI) * -3;
      p.line(x - 4, y + 1, x, y, i % 4 ? rim : gold, .38 + .52 * t);
      p.dot(x, y - 1, i % 4 ? silver : amber, .4 + .3 * t);
    }
    glint(p, 4, -33, 1 + 2.5 * t, t * .8);
    return;
  }
  rollingDust(p, t, { seed: 51, count: 23, width: 24, lift: 14, drift: -33, origin: -9, opacity: .57 });
  grit(p, t, { seed: 13, count: 19, reach: 15, height: 16, drift: -42, sparks: true });
  if (t < .56) {
    for (const [i, [x, y]] of [[-25, -4], [-32, -10], [-38, -7]].entries()) {
      const tail = x - 8 * easeOut(t), height = y - 5 * easeOut(t);
      p.polyline([[tail - 3, height + 1], [tail, height], [tail + 2, height - 1]], copper, 1 - t);
      p.line(tail, height, tail + 2, height - 1, i === 1 ? amber : gold, 1 - t * 1.3);
    }
  }
}

function fan(p, t, wake) {
  if (wake) {
    for (let blade = 0; blade < 7; blade++) {
      const u = (t * 2 + blade / 7) % 1, x = -20 - 37 * u;
      const y = -12 + Math.sin(blade * 2.1 + u * TAU) * (6 + u * 7);
      const a = (1 - u) * .73 + .14;
      p.beam(x - 16 + u * 5, y + 2, x, y - 1, 2.3, airDark, a);
      p.line(x - 10, y + 1, x, y - 1, air, a);
      p.line(x - 5, y, x, y - 1, airBright, a);
    }
    return;
  }
  const angle = TAU * (t * .35 + t * t * 2.4);
  for (let blade = 0; blade < 3; blade++) {
    const a = angle + blade * TAU / 3, r = 6 + t * 2.8;
    p.arc(0, -12, r, 1.7, a, a + .5 + t * .7, air, .58 + t * .35);
    p.dot(Math.cos(a + .35) * r, -12 + Math.sin(a + .35) * r * 1.04, airBright, .8);
  }
  glint(p, 0, -12, 1 + t * 2.5, .42 + .54 * t);
}

function capacitor(p, t, phase) {
  const edge = 44; // 3월드 단위/픽셀. 피해 사각형 좌우 132.
  if (phase === 'guide') {
    guide(p, -edge, edge, t, 'capacitor');
    return;
  }
  if (phase === 'windup') {
    for (const side of [-1, 1]) {
      const power = .34 + t * .48;
      crack(p, side * 8, -11, side * 16, -2, 9 + Math.floor(t * 6), power, 4);
      glint(p, side * 13, -3, 1 + t * 2, power);
    }
    return;
  }
  const pulse = .94 - .38 * t;
  for (const side of [-1, 1]) {
    for (let i = 0; i < 4; i++) {
      const toe = side * (14 + i * 9 + (i === 3 ? 3 : 0));
      const rise = i % 2 ? 20 : 24;
      crack(p, side * 8, -9, toe, -1, 124 + 41 * i + Math.floor(t * 4), pulse, 6, 2.8);
      crack(p, side * (12 + i * 6), -3, toe, -rise, 59 + 1 * i + Math.floor(t * 6), pulse * .70, 5, 2.0);
      glint(p, toe, -2, 1.1, pulse * .75);
    }
  }
  p.line(-edge, -1, edge, -1, gold, .72 - t * .25);
  if (t < .32) for (const sign of [-1, 1]) glint(p, sign * 11, -3, 4, 1 - t * 1.8);
}

function diode(p, t, phase) {
  if (phase === 'windup') {
    p.polyline([[-19, -2], [-11, -5], [-6, -5]], rim, .4 + t * .58);
    p.polyline([[12, -2], [18, -6], [24, -7]], gold, .34 + t * .58);
    p.line(15, -4, 20, -7, silver, .24 + t * .6);
    grit(p, t * .5, { seed: 9, count: 11, reach: 16, height: 7, drift: -13 });
    return;
  }
  const landing = phase === 'land';
  rollingDust(p, t, { seed: 33, count: 16, width: landing ? 37 : 24, lift: 11, drift: landing ? 0 : -12, opacity: .56 });
  grit(p, t, { seed: 21, count: 15, reach: landing ? 36 : 21, height: 13, drift: landing ? 0 : -21 });
}

function muzzle(p, t, active, large) {
  const size = large ? 1.28 : 1.;
  if (active) {
    const a = 1 - t;
    const length = 14 * size * easeOut(t + .28);
    p.poly([[0, -3], [length * .55, -4], [length, 0], [length * .65, 2], [0, 3]], copper, a);
    p.poly([[0, -2], [length * .62, -2], [length * .82, 0], [length * .51, 1], [0, 2]], amber, a);
    glint(p, 1, 0, 4 * size * a, a);
    grit(p, t, { seed: 27, count: 9, reach: 8, height: 5, drift: 11, y: 1, sparks: true });
    return;
  }
  const radius = (1.5 + 2.0 * t) * size;
  glint(p, 0, 0, radius + .7, .55 + .40 * t);
  p.arc(0, 0, radius + 1.2, 1.05, -1.2 - t, 1.2 + t, copper, .48 + .46 * t);
  for (let i = 0; i < 6; i++) {
    const theta = i * TAU / 6 + t * 1.7, u = (t * (1 + t) + i * .21) % 1;
    const r = (5 + (1 - u) * (9 - 2 * t)) * size;
    const x = Math.cos(theta) * r, y = Math.sin(theta) * r * .60;
    p.line(x, y, x * .75, y * .75, i % 3 ? copper : amber, .35 + .40 * t);
  }
}

function tracer(p, t, large) {
  const radius = large ? 5.2 : 4.1;
  const trail = large ? 22 : 18;
  p.glow(0, 0, radius + 4, gold, .22);
  p.poly([[-trail, 0], [-radius * 1.8, -radius * .6], [0, -radius],
    [radius, 0], [0, radius], [-radius * 1.8, radius * .54]], ink);
  p.poly([[-trail + 3, 0], [-radius * 1.2, -radius * .57], [0, -radius + 1],
    [radius - 1, 0], [0, radius - 1], [-radius * 1.2, radius * .42]], copper);
  p.poly([[-radius * 2, 0], [0, -radius * .64], [radius - 1, 0], [0, radius * .45]], amber);
  if (!large) p.line(-trail * .83, 0, -radius * 1.32, 0, gold, .79);
  p.line(-radius * .5, -.3, radius * .4, -.3, hot);
  for (let i = 0; i < 4; i++) {
    const u = (t + i / 4) % 1, x = -radius - u * trail;
    p.line(x - 2 - u * 3, i % 2 ? 2 + u : -2 - u, x, i % 2 ? 2 : -2, gold, 1 - u);
  }
}

function cable(p, t, phase) {
  if (phase === 'guide') {
    guide(p, 18, 82, t, 'lash'); // 케이블 판정 x 72~328.
    return;
  }
  if (phase === 'windup') {
    const a = .44 + t * .48;
    p.arc(33, -23, 9, 2, 3.1, 6.7, copper, a);
    p.arc(33, -23, 7, 1, 4.1, 6.25, gold, a);
    crack(p, 29, -30, 40, -16, 30 + Math.floor(t * 6), a, 5, 2.0);
    return;
  }
  const sag = Math.sin(t * Math.PI / 2) * 11;
  // 두 몸체 프레임의 단자 위치를 따라가며, 단자 아래 피복과 전류는 모두 낮은 유효 높이에 둔다.
  const [rootX, rootY] = t < .44 ? [62, -30] : [69, -41];
  const arc = [[rootX, rootY], [rootX + 3, -26], [71, -23 + sag * .25],
    [75, -25 + sag * .64], [79, -24 + sag]];
  const a = 1 - t * .24;
  for (let i = 1; i < arc.length; i++) {
    const [x, y] = arc[i - 1], [x2, y2] = arc[i];
    p.beam(x, y, x2, y2, i === 5 ? 7.5 : 8.5, ink, a);
    p.beam(x, y, x2, y2, 6, rust, a);
    p.beam(x, y - 1, x2, y2 - 1, 2.2, i === 1 ? rim : copper, a);
    p.line(x, y + 2, x2, y2 + 2, soot, a);
    p.line(x2 - 1, y2 - 3, x2 - 1, y2 + 2, gold, a * .75);
    p.line(x + 1, y + 4, x2, y2 + 6 + sag * .13, copper, .40 - t * .20);
  }
  const tipY = arc.at(-1)[1];
  p.poly([[77, tipY - 4], [81, tipY - 3], [82, tipY], [79, tipY + 3], [76, tipY + 2]], rim);
  p.poly([[77, tipY - 4], [81, tipY - 3], [80, tipY - 1], [77, tipY - 1]], silver);
  crack(p, Math.max(rootX, 65), -26, 78, tipY, 20 + Math.floor(t * 4), .95 - t * .36, 7, 2.6);
  glint(p, 79, tipY, 2.8, a);
  p.line(19, -4, 82, -4, copper, .60 - t * .23);
  if (t < .72) {
    p.polyline([[36, -9], [52, -13], [64, -18], [78, tipY + 3]], copper, .73 - t * .53);
    p.polyline([[46, -7], [60, -12], [74, tipY + 7]], gold, .52 - t * .50);
  }
}

function landing(p, t, active) {
  if (!active) {
    guide(p, -73, 73, t, 'landing'); // 내려찍기 x ±292.
    p.polyline([[-7, -10], [0, -4], [7, -10]], gold, .5 + .35 * t);
    p.line(-5, -12, 5, -12, copper, .53);
    return;
  }
  const a = .96 - t * .52;
  for (const side of [-1, 1]) {
    const last = 73, sweep = 16 + 53 * easeOut(t + .13);
    p.polyline([[0, -1], [side * 9, -3], [side * 19, -2], [side * 31, -5],
      [side * 43, -3], [side * 58, -4], [side * last, -1]], copper, a);
    p.polyline([[side * 5, -1], [side * (sweep * .58), -3], [side * sweep, -2],
      [side * last, -6]], gold, a);
    for (let i = 0; i < 5; i++) {
      const x = side * (7 + i * 14), h = [26, 19, 24, 19, 16][i];
      p.poly([[x - 2, -1], [x + side * (2 + t * 4), -h * (1 - t * .40)],
        [x + side * (5 + t * 4), -h * .48], [x + side * (9 + t * 4), -6],
        [x + side * 4, -1]], copper, a * .83);
      p.line(x + side * 3, -4, x + side * (2 + t * 4), -h * (1 - t * .40), gold, a * .77);
    }
    const wave = Math.min(72, 23 + 48 * easeOut(t));
    p.polyline([[side * (wave - 17), -3], [side * (wave - 7), -7], [side * wave, -15],
      [side * (wave + 1), -9], [side * (wave - 1), -4]], amber, .83 - t * .46);
  }
  if (t < .36) glint(p, 0, -3, 5 * (1 - t), 1 - t * 1.8);
  grit(p, t, { seed: 341, count: 34, reach: 67, height: 24, sparks: true, weight: 1.8 });
  rollingDust(p, t, { seed: 80, count: 25, width: 67, lift: 10, opacity: .59 });
}

function wave(p, t) {
  const rise = 12, a = .88 + Math.sin(t * TAU) * .08;
  p.poly([[-11, -1], [-5, -3], [-1, -6], [2, -rise], [4, -rise * .72],
    [4, -2], [0, -1]], ink, a);
  p.poly([[-9, -1], [-4, -3], [0, -6], [2, -rise], [4, -rise * .72], [3, -2]], copper, a);
  p.polyline([[-6, -1], [-1, -4], [2, -rise], [3, -rise * .74], [3, -2]], amber, a);
  p.line(-9, -1, 4, -1, gold, .71);
  p.glow(2, -5, 4, gold, .21);
}

function assembly(p, t, phase) {
  if (phase === 'intro') {
    rollingDust(p, t * .86, { seed: 39, count: 15, width: 47, lift: 9 });
    grit(p, t * .82, { seed: 90, count: 16, reach: 49, height: 12, sparks: true });
    const a = Math.sin(Math.PI * t) * .78;
    for (const y of [-31, -38, -45]) crack(p, -13, y, 13, y - 1, y + 53, a, 7, 1.2);
    return;
  }
  if (phase === 'stagger') {
    const a = .66 * (1 - t);
    crack(p, -17, -31, -30, -7, 60 + Math.floor(t * 7), a, 7, 3);
    crack(p, 14, -28, 29, -4, 48 + Math.floor(t * 9), a * .86, 7, 2);
    grit(p, t, { seed: 90, count: 13, reach: 38, height: 12, y: -20, sparks: true });
    return;
  }
  if (phase === 'surge-guide') {
    for (const side of [-1, 1]) {
      for (const [i, x] of [31, 53, 71].entries()) {
        const a = .45 + .50 * clamp(t * 1.9 - i * .17);
        p.polyline([[side * (x - 8), -9], [side * x, -5], [side * (x - 8), -1]], amber, a);
        p.line(side * (x - 12), -3, side * (x - 6), -3, copper, a);
      }
    }
    return;
  }
  if (phase === 'surge_windup') {
    for (const side of [-1, 1]) {
      crack(p, 0, -37, side * 33, -5, 42 + side + Math.floor(t * 5), .32 + t * .55, 9, 3.8);
      glint(p, side * 33, -6, 1.7 + t, .4 + t * .5);
    }
    return;
  }
  if (phase === 'death-dust') {
    rollingDust(p, t, { seed: 26, count: 27, width: 61, lift: 16 });
    grit(p, t, { seed: 15, count: 34, reach: 62, height: 16, sparks: true });
    return;
  }
  const death = phase === 'death';
  const surge = phase === 'surge';
  const age = death ? t : surge ? t * 3.8 : clamp((t - .22) / .78);
  if (age >= 1 || (!death && !surge && t < .22)) return;
  const a = (1 - age) * (death ? 1 : .92), y = surge ? -6 : -40;
  const random = new Rng(78);
  for (let i = 0; i < (death ? 15 : 8); i++) {
    const theta = i * TAU / (death ? 15 : 8) + random.range(-.13, .13);
    const r = easeOut(age + .15) * random.range(32, death ? 68 : 63);
    const x = Math.cos(theta) * r, y2 = Math.min(-2, y + Math.sin(theta) * r * .68);
    crack(p, x * .22, y + (y2 - y) * .22, x, y2, random.int(5, 60), a, 6, 3.6);
    p.dot(x, y2, amber, a);
  }
  if (age < .24) glint(p, 0, y, (death ? 8 : 5) * (1 - age * 2), a);
  const radius = easeOut(age + .16) * (death ? 61 : surge ? 51 : 48);
  const ellipse = angle => [Math.cos(angle) * radius, Math.min(-2, y + Math.sin(angle) * radius * .37)];
  for (const start of [0, Math.PI]) {
    const points = Array.from({length: 11}, (_, i) => ellipse(start + i * .125));
    p.polyline(points, copper, a * .69);
    p.polyline(points.slice(1, 5), amber, a * .78);
  }
  grit(p, age, { seed: 145, count: death ? 38 : 23, reach: 59, height: 20, y, sparks: true, weight: 1.7 });
  if (surge) rollingDust(p, age, { seed: 99, count: 15, width: 53, lift: 15 });
}

function clip(name, size, pivot, scale, count, draw, mode = 'phase') {
  return { name, size, pivot, scale, count, draw, mode };
}

const clips = [
  clip('dust-windup', [96, 60], [49, 49], 2, 12, (p, t) => metalDust(p, t, 'windup')),
  clip('dust-charge', [104, 56], [74, 46], 2, 10, (p, t) => metalDust(p, t, 'charge')),
  clip('fan-core', [48, 50], [24, 33], 2, 14, (p, t) => fan(p, t, false)),
  clip('fan-wake', [112, 60], [78, 40], 2, 12, (p, t) => fan(p, t, true), 'loop'),
  clip('capacitor-guide', [106, 34], [53, 24], 3, 12, (p, t) => capacitor(p, t, 'guide')),
  clip('capacitor-windup', [56, 40], [28, 28], 3, 12, (p, t) => capacitor(p, t, 'windup')),
  clip('capacitor-pulse', [106, 54], [53, 41], 3, 8, (p, t) => capacitor(p, t, 'pulse')),
  clip('diode-windup', [68, 47], [34, 37], 2, 10, (p, t) => diode(p, t, 'windup')),
  clip('diode-takeoff', [92, 54], [57, 41], 2, 10, (p, t) => diode(p, t, 'takeoff'), 'fade'),
  clip('diode-land', [96, 54], [48, 41], 2, 10, (p, t) => diode(p, t, 'land'), 'fade'),
  clip('coil-windup', [44, 34], [22, 17], 2, 12, (p, t) => muzzle(p, t, false, false)),
  clip('coil-flash', [52, 40], [20, 20], 2, 8, (p, t) => muzzle(p, t, true, false), 'fade'),
  clip('coil-tracer', [58, 24], [39, 12], 2, 8, (p, t) => tracer(p, t, false), 'loop'),
  clip('boss-cable-guide', [103, 38], [12, 27], 4, 12, (p, t) => cable(p, t, 'guide')),
  clip('boss-cable-windup', [66, 62], [16, 52], 4, 12, (p, t) => cable(p, t, 'windup')),
  clip('boss-cable', [115, 72], [19, 59], 4, 10, (p, t) => cable(p, t, 'lash')),
  clip('boss-shot-windup', [52, 40], [26, 20], 4, 12, (p, t) => muzzle(p, t, false, true)),
  clip('boss-shot-flash', [62, 42], [23, 24], 4, 9, (p, t) => muzzle(p, t, true, true), 'fade'),
  clip('boss-shot-tracer', [72, 28], [51, 14], 4, 8, (p, t) => tracer(p, t, true), 'loop'),
  clip('boss-landing-target', [164, 42], [82, 30], 4, 10, (p, t) => landing(p, t, false)),
  clip('boss-landing', [166, 64], [83, 50], 4, 10, (p, t) => landing(p, t, true)),
  clip('boss-wave', [40, 32], [24, 23], 4, 8, wave, 'loop'),
  ...['intro', 'overload', 'surge-guide', 'surge_windup', 'surge', 'stagger', 'death', 'death-dust'].map(phase =>
    clip(`boss-${phase.replace('_', '-')}`, [148, 105], [74, 90], 4, 16,
      (p, t) => assembly(p, t, phase), phase.startsWith('death') ? 'fade' : 'phase')),
];

function scaledPainter(painter, scale) {
  const coordinateCounts = { arc: 4, beam: 5, disc: 3, dot: 2, glow: 3, line: 4 };
  const result = Object.fromEntries(Object.entries(coordinateCounts).map(([name, count]) =>
    [name, (...args) => painter[name](...args.map((value, i) => i < count ? value * scale : value))]));
  for (const name of ['poly', 'polyline']) {
    result[name] = (points, ...args) => painter[name](points.map(([x, y]) => [x * scale, y * scale]), ...args);
  }
  return result;
}

function bake({ name, size, pivot, scale, count, draw, mode }) {
  // 효과의 월드 크기는 보존하며 벡터를 2월드 단위의 논리 픽셀에 다시 그린다.
  const density = scale / 2;
  const [w, h] = size.map(value => Math.ceil(value * density));
  pivot = pivot.map(value => value * density);
  scale = 2;
  const columns = Math.min(8, count), sw = w * columns, sh = h * Math.ceil(count / columns);
  const sheet = new Uint8Array(sw * sh * 4);
  for (let index = 0; index < count; index++) {
    const frame = createFrame(w, h), p = scaledPainter(painterFor(frame).place(...pivot), density);
    const t = index / (mode === 'loop' ? count : count - 1);
    if (mode !== 'fade' || t < 1) draw(p, t);
    const rgba = composite(frame, new Uint8ClampedArray(w * h * 4));
    for (let x = 0; x < w; x++) assert(!(rgba[x * 4 + 3] || rgba[((h - 1) * w + x) * 4 + 3]), `${name} 프레임 ${index} 상하 잘림`);
    for (let y = 0; y < h; y++) {
      assert(!(rgba[y * w * 4 + 3] || rgba[((y + 1) * w - 1) * 4 + 3]), `${name} 프레임 ${index} 좌우 잘림`);
      sheet.set(rgba.subarray(y * w * 4, (y + 1) * w * 4),
        ((Math.floor(index / columns) * h + y) * sw + (index % columns) * w) * 4);
    }
  }
  const file = `${name}.png`;
  writeFileSync(new URL(file, output), encodePNG(sw, sh, sheet));
  return { file, frameSize: [w, h], columns, count, pivot, scale };
}

mkdirSync(output, { recursive: true });
const metadata = Object.fromEntries(clips.map(def => [def.name, bake(def)]));
writeFileSync(new URL('animations.json', output), JSON.stringify(metadata, null, 2) + '\n');
const sha256 = Object.fromEntries(['animations.json', ...Object.values(metadata).map(data => data.file)].map(file => [
  file, createHash('sha256').update(readFileSync(new URL(file, output))).digest('hex'),
]));
const provenance = {
  generator: 'scripts/bake-effects/enemy-quality.mjs',
  toolkit: 'PixelFX',
  source: 'https://github.com/patch-gg/pixelfx',
  license: 'MIT',
  method: '프로젝트 적의 판정, 몸체 피벗, 장치 재료에 맞춘 독자 셰이프와 시드 고정 입자를 제작했다. PixelFX의 화가, 난수, RGBA 합성, PNG 인코더를 사용했다.',
  scale: '개별 PNG의 원본 픽셀을 메타데이터의 월드 배율로 최근접 확대한다.',
  sha256,
};
writeFileSync(new URL('provenance.json', output), JSON.stringify(provenance, null, 2) + '\n');
console.log(`전투 시트 ${clips.length}종. 모든 프레임 경계 검사 통과.`);
