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
  [76,93], [79,139,91,175,114,188], [140,203,169,177,191,136],
  [188,192,168,239,137,245], [102,251,76,221,69,179],
  [63,144,66,109,76,93],
];
const sideLoad = [
  [154,105], [173,98,193,99,210,84], [209,93,199,100,184,102],
  [174,104,162,104,154,105],
];
const downLoad = [
  [70,102], [78,151,92,175,119,182], [145,188,163,167,180,142],
  [170,194,153,219,130,221], [102,224,80,201,72,168],
  [67,145,67,120,70,102],
];
const sideStreaks = [
  [[162,121],[210,125],[247,124],[214,128]],
  [[251,123],[275,120],[300,117],[277,122]],
  [[232,134],[250,131],[270,130]],
];
const downStreaks = [
  [[88,211],[101,229],[116,235],[102,231]],
  [[125,240],[144,238],[155,231],[144,240]],
  [[162,222],[169,213],[175,201]],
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
      // 실제 옆베기의 밝은 면은 기사 키의 약 1.6×1.1배다.
      // 워든의 발높이와 검을 쥔 앞손을 기준으로 같은 비율을 잡는다.
      if (!down && index === 1) {
        const gripX = air ? 161 : 154;
        const gripY = air ? 100 : 105;
        x = gripX + (x-gripX)*.53;
        y = gripY + (y-gripY)*.85;
      } else if (!down) {
        x = air ? 128 + (x-82)*.55 : 128 + (x-76)*.53;
        y = air ? 137 + (y-128)*1.10 : 136 + (y-146)*1.18;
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
        ? [[89,192],[102,209],[99,199],[117,217],[114,208],[131,219]]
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
