// Electrical channels use pixelfx's Sprite Fusion lightning recipe
// (https://www.spritefusion.com/pixel-art-vfx/lightning), MIT, Copyright (c) 2026 Hugo Duprez.
import { composite, createFrame, fit, painterFor, rng } from '../../.local-tools/pixelfx/src/core/index.js';
import { bowed, crackle, stroke, zigzag } from '../../.local-tools/pixelfx/src/fx/lightning/_lib.js';
import { encodePNG } from '../../.local-tools/pixelfx/tools/lib/png.mjs';

// Each row is a blade direction. Each pair of electrodes is on the inner lip
// of that exposure's silhouette, in pixels relative to its alpha bounds.
const exposures = [
  [[75, 25, 108, 59, 5], [108, 59, 60, 76, 3], [73, 29, 46, 36, 2], [54, 35, 42, 38, 1]],
  [[20, 89, 64, 126, -4], [64, 126, 98, 95, -5], [21, 46, 24, 73, 3], [22, 66, 25, 81, 2]],
];
const palette = fit(['#132a62', '#124680', '#185eb2', '#1b8adf', '#35caff', '#8cf6ff', '#dbffff', '#f4ffff'], 8);
const size = 160;
const width = size * 4;
const sheet = new Uint8Array(width * size * 2 * 4);
for (const [row, exposuresForBlade] of exposures.entries()) {
  for (const [i, [x, y, endX, endY, bow]] of exposuresForBlade.entries()) {
    const frame = createFrame(size, size);
    const pen = painterFor(frame).place(0, 0);
    const random = rng(731, row, i);
    const channel = bowed(random, x, y, endX, endY, bow, .30, .14);
    if (i < 2) {
      const trunk = channel.paths[0].pts;
      const [jx, jy] = trunk[Math.floor(trunk.length * .6)];
      const [dx, dy] = row === 0 ? [13, -3] : [-5, 12];
      const fork = zigzag(random, jx, jy, jx + dx, jy + dy, .23, 0);
      channel.paths.push({ pts: fork.paths[0].pts, w: .55 });
      stroke(pen, channel, 1, palette, 1.14, { light: .33 });
      pen.glow(endX, endY, 7, palette[4], .38);
    } else {
      crackle(pen, channel, i === 2 ? .52 : .21, palette, .18);
    }
    const rgba = new Uint8ClampedArray(size * size * 4);
    composite(frame, rgba);
    for (let line = 0; line < size; line++) {
      const start = line * size * 4;
      sheet.set(rgba.subarray(start, start + size * 4), ((row * size + line) * width + i * size) * 4);
    }
  }
}
process.stdout.write(encodePNG(width, 2 * size, sheet));
