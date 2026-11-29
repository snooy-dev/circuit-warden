import { hex } from '../../.local-tools/pixelfx/src/core/index.js';

// 포고 GIF의 0기준 50~52번(3330~3530ms). 51번의 적중 섬광에 섞인
// 검광은 경계가 흐리므로 검 쪽에 가늘게 식는 워든의 잔광으로 해석했다.
export const downDurations = [70, 70, 60];

const white = hex('#ffffff');
const gray = hex('#bcbcbc');

// 워든 몸체 셀 원점 기준. 픽셀 하나는 출력에서 2×2다.
const cut = [
  [42, 43],
  [35, 63, 41, 86, 55, 95],
  [65, 102, 81, 93, 77, 83],
  [75, 78, 69, 75, 66, 79],
  [68, 72, 74, 69, 78, 74],
  [83, 72, 87, 67, 89, 62],
  [96, 80, 94, 101, 85, 111],
  [74, 125, 53, 124, 43, 113],
  [32, 102, 29, 86, 32, 70],
  [34, 58, 38, 49, 42, 43],
];

const afterimage = [
  [38, 58],
  [37, 76, 42, 90, 52, 102],
  [56, 107, 61, 110, 67, 112],
  [51, 110, 41, 101, 36, 86],
  [33, 77, 34, 67, 38, 58],
];

function sampleCurve([start, ...segments]) {
  const points = [start];
  for (const [cx, cy, dx, dy, x, y] of segments) {
    const [ax, ay] = points.at(-1);
    for (let step = 1; step <= 12; step++) {
      const t = step / 12;
      const u = 1 - t;
      points.push([
        u ** 3 * ax + 3 * u ** 2 * t * cx + 3 * u * t ** 2 * dx + t ** 3 * x,
        u ** 3 * ay + 3 * u ** 2 * t * cy + 3 * u * t ** 2 * dy + t ** 3 * y,
      ]);
    }
  }
  return points;
}

export function drawDown(p, index) {
  if (index === 0) p.poly(sampleCurve(cut), white);
  if (index === 1) {
    p.poly(sampleCurve(afterimage), gray);
  }
}
