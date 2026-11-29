// White-core contact discharge, using pixelfx lightning subdivision/trace.
// MIT License, Copyright (c) 2026 Hugo Duprez, https://www.spritefusion.com/pixel-art-vfx/lightning
import assert from 'node:assert/strict';
import { readFileSync, writeFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const toolkit = pathToFileURL(resolve(process.env.PIXELFX_DIR ??
  fileURLToPath(new URL('../../.local-tools/pixelfx/', import.meta.url))) + '/');
const { composite, createFrame, hex, painterFor, Rng } = await import(new URL('src/core/index.js', toolkit));
const { zigzag, trace } = await import(new URL('src/fx/lightning/_lib.js', toolkit));
const { encodePNG } = await import(new URL('tools/lib/png.mjs', toolkit));
const out = new URL('../../assets/levels/power-supply/', import.meta.url);
const data = JSON.parse(readFileSync(new URL('power-entry.json', out), 'utf8'));
const map = JSON.parse(readFileSync(new URL('map.json', out), 'utf8'));
const spawn = map.spawns.find(({ id }) => id === 'start');
const { scale, frameSize: [width, height], pivot, columns, count } = data;
const [landingX, landingY] = [(spawn.x - spawn.entry_origin[0]) / scale,
  (spawn.feet_y - spawn.entry_origin[1]) / scale];
const impactFrame = data.impactMs / data.durationsMs[0];
assert.equal(impactFrame, 4);
assert.equal(count, 17);
assert(data.durationsMs.every(ms => ms === 20), '기존 등장 시점과 340ms 수명을 유지한다.');
// 기존 원화의 접점 위치를 유지해 실장 단자의 배치를 바꾸지 않는다.
const sourceX = 14;
const white = hex('#e5f3fa'), pale = hex('#abcde8'), blue = hex('#638aaa');
const arcs = [29, 51].map(seed => {
  const r = new Rng(seed);
  return Array.from({length:25},(_,j) => {
    const t=j/24;
    if(j===0) return [sourceX,0];
    if(j===24) return [landingX,landingY];
    return [sourceX*(1-t)+landingX*t+Math.sin(Math.PI*t)*(5*Math.sin(t*Math.PI*3)+r.range(-4,4)),
            landingY*t+r.range(-2,2)];
  });
});
const sheetWidth = width * columns, sheetHeight = height * Math.ceil(count / columns);
const sheet = new Uint8Array(sheetWidth * sheetHeight * 4);
let connectedFrames = 0;

for (let i = 0; i < count; i++) {
  const frame = createFrame(width, height);
  const p = painterFor(frame).place(...pivot);
  const after = i - impactFrame;
  if (i < impactFrame) {
    const r = new Rng(90 + (i >> 1));
    const tip = zigzag(r, sourceX, 0, sourceX + r.range(-4, 4), 4 + i * 3, .16, 0);
    trace(p, tip.paths[0].pts, i < 2 ? pale : white);
    if (i >= 2) trace(p, arcs[0], pale, 1, 0, Math.round(arcs[0].length * (i === 2 ? .25 : .65)));
  } else if (after <= 2 || after === 4 || after === 5) {
    const points = arcs[after <= 2 ? 0 : 1];
    // 축소 화면에서도 밝은 몸통이 읽히도록 중심 세 픽셀과 좁은 테두리를 그린다.
    for (const offset of [-2, 2]) {
      trace(p, points.map(([x, y]) => [x + offset, y]), pale, .85);
    }
    for (const offset of [-1, 0, 1]) {
      trace(p, points.map(([x, y]) => [x + offset, y]), white);
    }
    if (after === 0) {
      for (const [at,side] of [[8,-1],[16,1]]) {
        const [x,y]=points[at];
        trace(p,zigzag(new Rng(200+at),x,y,x+side*9,y+13,.12,0).paths[0].pts,pale);
      }
    }
    for (const offset of [-1, 0, 1]) {
      p.line(landingX-8,landingY+offset,landingX+9,landingY+offset,white);
    }
    connectedFrames++;
  }
  // 긴 줄기는 곧 끊기고, 나타나는 몸 가까이의 짧은 전류만 식는다.
  if (after >= 1 && after < 11) {
    const r = new Rng(140 + (after >> 1));
    const side = after % 4 < 2 ? -1 : 1;
    const x = landingX + side * 7;
    const y = landingY - 17;
    const body = zigzag(r, x, y-7, x+side*3, y+5, .18, 0).paths[0].pts;
    trace(p,body,after < 5 ? pale : blue,1);
    if (after < 5) {
      const travel = after * 2;
      for (const sign of [-1,1]) {
        p.line(landingX+sign*(6+travel), landingY-3,
               landingX+sign*(8+travel), landingY-4, pale);
      }
    }
  }
  const rgba = new Uint8ClampedArray(width * height * 4);
  composite(frame, rgba, null);
  const alphaAt = (x, y) => rgba[((pivot[1] + y) * width + pivot[0] + x) * 4 + 3];
  for (let x=0;x<width;x++) assert(!rgba[x*4+3] && !rgba[((height-1)*width+x)*4+3], '상하 잘림');
  for (let y=0;y<height;y++) assert(!rgba[y*width*4+3] && !rgba[((y+1)*width-1)*4+3], '좌우 잘림');
  if (i === impactFrame) {
    assert.equal(alphaAt(sourceX,0),255,'단자 접점');
    assert.equal(alphaAt(landingX,landingY),255,'착지 접점');
  }
  if (i === count-1) assert(!rgba.some(Boolean),'마지막 프레임은 비어 있어야 한다.');
  for (let y=0;y<height;y++) {
    const start=y*width*4, row=Math.floor(i/columns)*height+y;
    sheet.set(rgba.subarray(start,start+width*4),(row*sheetWidth+(i%columns)*width)*4);
  }
}
assert.equal(connectedFrames,5,'전 구간 방전은 60ms와 40ms 두 펄스로 재생한다.');
writeFileSync(new URL(data.file,out),encodePNG(sheetWidth,sheetHeight,sheet));
console.log(`Baked ${count} frames; full connection ${connectedFrames*20}ms; metadata unchanged.`);
