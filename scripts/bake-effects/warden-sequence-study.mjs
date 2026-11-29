import { mkdirSync, writeFileSync } from 'node:fs';
import { createFrame, painterFor } from '../../.local-tools/pixelfx/src/core/index.js';
import { encodePNG } from '../../.local-tools/pixelfx/tools/lib/png.mjs';
import { drawSide, sideDurations } from './warden-side-shapes.mjs';
import { drawDown, downDurations } from './warden-down-shapes.mjs';

// 몸체와 같은 월드 픽셀·발 기준점을 쓰되 검광은 원본 영상의 시계로 재생한다.
const width = 512, height = 448;
const output = new URL('../../art/warden/nail-sequence-study/', import.meta.url);
const timings = { ...sideDurations, down: downDurations };

export function bakeSequenceStudy() {
  mkdirSync(output, {recursive: true});
  for (const [motion, durations] of Object.entries(timings)) {
    const sheetWidth = width * durations.length;
    const sheet = new Uint8Array(sheetWidth * height * 4);
    for (let index = 0; index < durations.length; index++) {
      const frame = createFrame(width/2, height/2);
      const painter = painterFor(frame).place(64, 68);
      if (motion === 'down') drawDown(painter, index);
      else drawSide(painter, motion, index);

      // 반투명 잔광의 원래 RGB를 보존하는 straight-alpha PNG.
      const pixels = new Uint8Array(frame.color.buffer, frame.color.byteOffset, frame.color.byteLength);
      for (let y = 0; y < height; y++) {
        for (let x = 0; x < width; x++) {
          const src = 4 * (Math.floor(y/2) * frame.w + Math.floor(x/2));
          const dest = 4 * (y * sheetWidth + index * width + x);
          sheet.set(pixels.subarray(src, src + 4), dest);
        }
      }
    }
    writeFileSync(new URL(motion + '.png', output), encodePNG(sheetWidth, height, sheet));
  }
  writeFileSync(new URL('timing.json', output), JSON.stringify(timings, null, 2) + '\n');
}
