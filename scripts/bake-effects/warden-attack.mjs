import { writeFileSync } from 'node:fs';
import { createFrame, composite, hex, painterFor } from '../../.local-tools/pixelfx/src/core/index.js';
import { encodePNG } from '../../.local-tools/pixelfx/tools/lib/png.mjs';

const width = 512, height = 448, columns = 5;
const output = new URL('../../assets/warden-fx/', import.meta.url);
const [blue, cyan, ice, white] = ['#178ad0','#27cce9','#a2f7ff','#f0ffff'].map(hex);

// 검이 몸 뒤로 빠지는 세 번째 포즈에서 아래쪽 궤적이 검끝과 연결된다.
// 도형은 검을 기준으로 그린 닫힌 베지에 윤곽이다.
const sideFan = [
  [76,102], [125,119,195,124,224,113], [252,102,234,85,169,69],
  [227,68,310,79,324,101], [340,127,303,145,254,145],
  [188,146,134,129,87,114], [123,123,155,126,177,127],
  [140,120,94,112,76,102],
];
const downFan = [
  [88,68], [62,42,54,40,42,47], [0,73,-6,167,30,215],
  [62,272,141,302,171,253], [185,236,190,210,190,182],
  [172,219,155,229,133,224], [144,224,147,219,151,216], [110,233,59,202,46,166], [30,138,30,119,34,106],
  [35,74,44,46,61,50], [70,55,82,65,88,68],
];
const sideLoad = [
  [154,105], [173,98,193,99,210,84], [209,93,199,100,184,102],
  [174,104,162,104,154,105],
];
const downLoad = [
  [89,107], [63,102,47,106,41,125], [26,160,58,211,98,224],
  [132,236,160,223,174,196], [170,236,151,255,121,255],
  [75,255,24,211,18,161], [13,124,32,95,59,100], [74,101,80,106,89,107],
];
const sideStreaks = [
  [[162,121],[210,125],[247,124],[214,128]],
  [[251,123],[275,120],[300,117],[277,122]],
  [[232,134],[250,131],[270,130]],
];
const downStreaks = [
  [[62,225],[92,245],[111,252],[90,247]],
  [[120,255],[143,257],[157,254],[144,259]],
  [[165,253],[176,246],[183,237]],
];

function contour(points) {
  const result = [points[0]];
  for (const [cx,cy,dx,dy,x,y] of points.slice(1)) {
    const [ax,ay] = result.at(-1);
    for (let step=1; step<=20; step++) {
      const t=step/20, s=1-t;
      result.push([s**3*ax+3*s*s*t*cx+3*s*t*t*dx+t**3*x,
                   s**3*ay+3*s*s*t*cy+3*s*t*t*dy+t**3*y]);
    }
  }
  return result;
}

function render(name, index) {
  const down = name === 'down', air = name === 'air';
  const frame = createFrame(width/2,height/2);
  const painter = painterFor(frame).place(64,68);
  function project(points) {
    return points.map(([x,y]) => {
      if (air && index === 1) { x += 7; y -= 5; }
      else if (air) {
        y = 103+(y-103)*1.12-(x-76)*.145;
        x = 82+(x-76)*.94;
      }
      return [x/2,y/2];
    });
  }
  if (index === 3) {
    for (const [i, streak] of (down ? downStreaks : sideStreaks).entries()) {
      painter.poly(project(streak),i === 0 ? ice : cyan);
      painter.polyline(project(streak.slice(0,2)),i === 0 ? white : blue);
    }
  } else {
    const load = index === 1;
    const shape = down ? (load ? downLoad : downFan) : (load ? sideLoad : sideFan);
    const boundary = project(contour(shape));
    painter.poly(boundary,white);
    // 아래와 바깥쪽 가장자리만 식는다. 밝은 면은 넓게 남긴다.
    painter.polyline(boundary.slice(0,7),ice);
    const mask = frame.color.slice();
    const pixel = (x,y) => mask[y*frame.w+x] || 0;
    for (let y=2; y<frame.h-2; y++) for (let x=2; x<frame.w-2; x++) {
      if (!pixel(x,y)) continue;
      const inward = down ? -1 : 1;
      if (!pixel(x+inward,y+1)) frame.color[y*frame.w+x]=blue;
      else if (!pixel(x+2*inward,y+2)) frame.color[y*frame.w+x]=cyan;
      else if (!pixel(x+2*inward,y+4)) frame.color[y*frame.w+x]=ice;
    }
    if (!load) {
      const seam = down
        ? [[38,187],[55,207],[51,196],[75,218],[70,207],[92,224]]
        : [[247,131],[272,121],[266,127],[286,118],[282,124],[299,115]];
      painter.polyline(project(seam),cyan);
      painter.polyline(project(seam.slice(2,4)),ice);
    }
  }
  const rgba = new Uint8ClampedArray(frame.w*frame.h*4);
  composite(frame,rgba,null);
  return rgba;
}

for (const name of ['ground','air','down']) {
  const sheetWidth = columns*width;
  const sheet = new Uint8Array(sheetWidth*height*4);
  for (const index of [1,2,3]) {
    const rgba = render(name,index);
    for (let y=0; y<height; y++) for (let x=0; x<width; x++) {
      const src = (Math.floor(y/2)*width/2+Math.floor(x/2))*4;
      sheet.set(rgba.subarray(src,src+4),(y*sheetWidth+index*width+x)*4);
    }
  }
  writeFileSync(new URL(name+'.png',output),encodePNG(sheetWidth,height,sheet));
}
