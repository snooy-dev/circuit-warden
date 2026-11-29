import { mkdirSync, writeFileSync } from 'node:fs';
import { composite } from '../../../.local-tools/pixelfx/src/core/index.js';
import { encodePNG } from '../../../.local-tools/pixelfx/tools/lib/png.mjs';

import { drawCut } from './ribbon-cut.mjs';

const cellWidth = 512;
const cellHeight = 448;
const output = new URL('./ribbon-cut/', import.meta.url);
function bakeGameSheets() {
  mkdirSync(output, {recursive: true});
  for (const name of ['ground','air','down']) {
    const sheetWidth = 5*cellWidth;
    const sheet = new Uint8Array(sheetWidth*cellHeight*4);
    for (const index of [1,2,3]) {
      const frame = drawCut(name, index);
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

bakeGameSheets();
