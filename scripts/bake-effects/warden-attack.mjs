import { mkdirSync, writeFileSync } from 'node:fs';
import { createFrame, composite, hex, painterFor } from '../../.local-tools/pixelfx/src/core/index.js';
import { encodePNG } from '../../.local-tools/pixelfx/tools/lib/png.mjs';

// 원본 검날의 색을 빌려 발광선과 식어가는 안쪽 날을 그린다.
const colors = ['#0091e5', '#00c3ed', '#5bf7f9', '#a3fdfd', '#dcffff'].map(hex);
const output = new URL('../../assets/warden-fx/', import.meta.url);
mkdirSync(output, {recursive: true});

// 네 점은 원본 256×224 셀에서 잰 시작점, 두 조절점, 끝점이다.
// 한 줄의 바깥 가장자리를 고정하고 그 안쪽에 가는 색 띠를 겹친다.
function cut(painter, points, width, heat) {
  const edges = [[], [], [], []];
  for (let step = 0; step <= 64; step++) {
    const t = step / 64;
    const u = 1 - t;
    const [a, b, c, d] = points;
    const curve = i => u**3*a[i] + 3*u*u*t*b[i] + 3*u*t*t*c[i] + t**3*d[i];
    const tangent = i => u*u*(b[i]-a[i]) + 2*u*t*(c[i]-b[i]) + t*t*(d[i]-c[i]);
    const dx = tangent(0), dy = tangent(1);
    const weight = width * Math.pow(Math.sin(Math.PI*t), 0.9) / Math.hypot(dx,dy);
    for (const [index, depth] of [0, 0.46, 0.78, 1].entries()) {
      edges[index].push([(curve(0) - dy*weight*depth)/2, (curve(1) + dx*weight*depth)/2]);
    }
  }
  const shades = heat === 2 ? [4,3,2] : heat === 1 ? [3,2,1] : [2,1,0];
  for (let band = 2; band >= 0; band--) {
    painter.poly(edges[0].concat(edges[band+1].slice().reverse()), colors[shades[band]]);
  }
}

// 검을 오른쪽으로 뻗는 2번 포즈, 뒤로 빠지는 3번 포즈, 회수하는 4번 포즈.
// 공중의 손목은 지상보다 앞에 있어 호를 조금 더 가파르게 기울인다.
const motions = {
  ground: [
    [[[155,83],[171,80],[185,86],[184,98]], 6, 1],
    [[[159,79],[255,91],[197,146],[76,102]], 16, 2],
    [[[202,108],[196,121],[168,128],[146,121]], 5, 0],
  ],
  air: [
    [[[163,77],[179,76],[192,82],[190,96]], 6, 1],
    [[[167,74],[255,76],[197,144],[82,102]], 17, 2],
    [[[206,101],[204,116],[176,128],[154,120]], 5, 0],
  ],
  down: [
    [[[70,102],[52,143],[85,191],[137,195]], -13, 2],
    [[[88,68],[25,147],[118,254],[165,159]], -16, 2],
    [[[102,192],[124,210],[155,203],[163,182]], -6, 0],
  ],
};

for (const [name, poses] of Object.entries(motions)) {
  const sheetWidth = 5*256;
  const sheet = new Uint8Array(sheetWidth*224*4);
  for (const [index, pose] of poses.entries()) {
    const frame = createFrame(128,112);
    cut(painterFor(frame).place(0,0), ...pose);
    const rgba = new Uint8ClampedArray(128*112*4);
    composite(frame, rgba, null);
    for (let y = 0; y < 224; y++) for (let x = 0; x < 256; x++) {
      const src = (Math.floor(y/2)*128+Math.floor(x/2))*4;
      sheet.set(rgba.subarray(src,src+4), (y*sheetWidth+(index+1)*256+x)*4);
    }
  }
  writeFileSync(new URL(name+'.png',output), encodePNG(sheetWidth,224,sheet));
}
