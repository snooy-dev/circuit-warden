import { mkdirSync, writeFileSync } from 'node:fs';
import { composite, createFrame, hex, painterFor } from '../../.local-tools/pixelfx/src/core/index.js';
import { encodePNG } from '../../.local-tools/pixelfx/tools/lib/png.mjs';

const cellWidth = 512;
const cellHeight = 448;
const output = new URL('../../assets/warden-fx/', import.meta.url);
const white = hex('#efffff');
const ice = hex('#b5f9ff');
const cyan = hex('#38deed');
const blue = hex('#148ac1');

// 각 경로는 시작점과 3차 베지에 구간들이다. 좌표 단위는 월드 픽셀이다.
// 옆베기의 윗자락은 길고 날카롭고, 아랫자락은 바닥에 눕듯 넓게 풀린다.
const side = [
  [0, 0], [29, 1, 71, 7, 95, 21], [114, 31, 130, 45, 133, 59],
  [136, 78, 93, 88, 52, 88], [41, 88, 29, 88, 19, 86],
  [38, 80, 58, 72, 70, 63], [83, 53, 79, 42, 65, 34],
  [49, 25, 35, 22, 19, 18], [29, 18, 37, 19, 45, 20],
  [31, 13, 16, 10, 6, 8], [19, 9, 27, 10, 35, 11],
  [24, 6, 10, 3, 0, 0],
];
// 아래 베기는 검 쪽 끝이 높이 서고, 반대편 짧은 붓끝이 안으로 말린다.
const down = [
  [19, 0], [13, 28, 12, 63, 28, 87], [39, 102, 55, 107, 69, 101],
  [81, 96, 84, 84, 78, 77], [71, 70, 59, 74, 48, 81],
  [55, 72, 59, 68, 60, 64], [68, 68, 74, 67, 80, 63],
  [84, 67, 87, 69, 90, 67], [98, 61, 101, 53, 103, 46],
  [106, 52, 106, 59, 106, 62], [115, 57, 120, 47, 123, 39],
  [125, 76, 114, 112, 91, 136], [67, 161, 43, 157, 26, 139],
  [3, 116, -3, 70, 2, 42], [5, 23, 13, 9, 19, 0],
];

function flatten(path) {
  const points = [path[0]];
  for (const [cx, cy, dx, dy, x, y] of path.slice(1)) {
    const [ax, ay] = points.at(-1);
    for (let step = 1; step <= 20; step++) {
      const t = step / 20, u = 1 - t;
      points.push([u**3*ax + 3*u*u*t*cx + 3*u*t*t*dx + t**3*x,
                   u**3*ay + 3*u*u*t*cy + 3*u*t*t*dy + t**3*y]);
    }
  }
  return points;
}

function project(name, index, x, y) {
  // 512×448 셀에서 몸체의 (0,0)은 (128,136), 논리 픽셀은 2×2다.
  if (name === 'down') {
    const early = index === 1;
    return [(128 + (early ? 67 + x*.88 : 66 + x))/2,
            (136 + (early ? 101 + y*.78 : 90 + y*1.025))/2];
  }
  const air = name === 'air';
  if (index === 1) {
    return [(128 + (air ? 161 : 154) + x*.24)/2,
            (136 + (air ? 86 : 91) + y*.17)/2];
  }
  return [(128 + (air ? 127 + x*.965 : 120 + x*1.06))/2,
          (136 + (air ? 47 + y*1.05 - x*.055 : 45 + y*1.025))/2];
}

function render(name, index) {
  const vertical = name === 'down';
  const frame = createFrame(cellWidth/2, cellHeight/2);
  const painter = painterFor(frame).place(0, 0);
  const map = points => points.map(([x,y]) => project(name, index, x, y));
  if (index === 3) {
    const streaks = vertical ? [
      [[18,112],[29,132],[44,143],[31,137]], [[57,150],[77,143],[90,134],[76,147]],
      [[100,121],[109,108],[113,98],[108,115]],
    ] : [
      [[12,79],[42,84],[82,80],[54,86],[31,86]],
      [[82,77],[105,69],[124,60],[109,71]],
    ];
    for (const stroke of streaks) painter.poly(map(stroke), ice);
    return frame;
  }

  painter.poly(map(flatten(vertical ? down : side)), white);

  // 흰 원형 안에서만 색을 입혀 붓끝과 안쪽 빈 공간을 그대로 둔다.
  const silhouette = frame.color.slice();
  for (let y = 4; y < frame.h-4; y++) {
    for (let x = 4; x < frame.w-4; x++) {
      const i = y*frame.w + x;
      if (!silhouette[i]) continue;
      const offset = vertical ? -1 : 1;
      if (!silhouette[i + frame.w + offset]) frame.color[i] = blue;
      else if (!silhouette[i + 2*frame.w + 2*offset]) frame.color[i] = cyan;
      else if (!silhouette[i + 4*frame.w + 2*offset]) frame.color[i] = ice;
    }
  }
  if (index !== 2) return frame;
  const current = vertical
    ? [[25,111],[41,128],[40,122],[56,137],[67,140],[65,136],[79,135]]
    : [[84,72],[97,65],[94,70],[109,62],[107,65],[119,58]];
  const filament = createFrame(frame.w, frame.h);
  painterFor(filament).place(0, 0).polyline(map(current), cyan);
  for (let i=0; i<silhouette.length; i++) {
    if (silhouette[i] && filament.color[i]) frame.color[i] = filament.color[i];
  }
  return frame;
}

function bakeGameSheets() {
  mkdirSync(output, {recursive: true});
  for (const name of ['ground','air','down']) {
    const sheetWidth = 5*cellWidth;
    const sheet = new Uint8Array(sheetWidth*cellHeight*4);
    for (const index of [1,2,3]) {
      const frame = render(name, index);
      const rgba = new Uint8ClampedArray(frame.w*frame.h*4);
      composite(frame, rgba, null);
      for (let y=0; y<cellHeight; y++) for (let x=0; x<cellWidth; x++) {
        const src = (Math.floor(y/2)*frame.w + Math.floor(x/2))*4;
        sheet.set(rgba.subarray(src,src+4), (y*sheetWidth+index*cellWidth+x)*4);
      }
    }
    writeFileSync(new URL(name+'.png',output), encodePNG(sheetWidth,cellHeight,sheet));
  }
}

if (process.argv.includes('--study')) {
  const { execFileSync } = await import('node:child_process');
  const { fileURLToPath } = await import('node:url');
  const python = fileURLToPath(new URL('../../.local-tools/python/Scripts/python.exe', import.meta.url));
  execFileSync(python, [fileURLToPath(new URL('./warden-sprite-study.py', import.meta.url))], { stdio: 'inherit' });
} else {
  bakeGameSheets();
}
