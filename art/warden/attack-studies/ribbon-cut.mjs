// The two edges of each ribbon are keyed in logical pixels, from the first tip
// through the turn to the second tip. Both edges meet at the ends.
import { createFrame, hex, painterFor, rng } from '../../../.local-tools/pixelfx/src/core/index.js';
import { bowed } from '../../../.local-tools/pixelfx/src/fx/lightning/_lib.js';

const ink = ['#164489', '#126abd', '#138fcf', '#19c3e0', '#6feef0', '#cafff5', '#f3fffa'].map(hex);
const side = {
  outer: [[0,0],[24,3],[46,9],[60,16],[66,23],[65,29],[57,35],[43,40],[22,43],[7,44]],
  inner: [[0,0],[21,6],[33,12],[41,18],[43,23],[41,28],[36,32],[28,36],[17,40],[7,44]],
};
const down = {
  outer: [[62,19],[62,34],[57,49],[51,61],[41,71],[29,76],[17,73],[7,61],[1,43],[1,23],[10,0]],
  inner: [[62,19],[56,33],[49,43],[42,50],[35,54],[29,55],[22,53],[16,47],[11,37],[8,21],[10,0]],
};

// Sample a Catmull-Rom curve through measured edge landmarks.
function edgeAt(points, t) {
  const last = points.length - 1;
  const u = Math.max(0, Math.min(last, t * last));
  const i = Math.min(last - 1, Math.floor(u)), f = u - i;
  const [a,b,c,d] = [-1,0,1,2].map(k => points[Math.max(0, Math.min(last, i + k))]);
  return [0,1].map(k => .5 * (2*b[k] + (-a[k]+c[k])*f
    + (2*a[k]-5*b[k]+4*c[k]-d[k])*f*f + (-a[k]+3*b[k]-3*c[k]+d[k])*f*f*f));
}

function ribbonPoint(shape, t, depth) {
  const a = edgeAt(shape.outer, t), b = edgeAt(shape.inner, t);
  return a.map((v, i) => v + (b[i] - v) * depth);
}

function band(p, shape, start, end, outer, inner, color) {
  const front = [], back = [];
  for (let i = 0; i <= 48; i++) {
    const u = i / 48, t = start + (end - start) * u;
    front.push(ribbonPoint(shape, t, outer(u)));
    back.push(ribbonPoint(shape, t, inner(u)));
  }
  p.poly(front.concat(back.reverse()), color);
}

// A single charge packet widens the emissive material towards its contact.
// Both feet of the corona overlap this hot patch; only its belly clears the rim.
function flash(p, shape, from, to, contact, seed, strength) {
  const width = u => Math.sin(Math.PI * u) ** .65;
  band(p, shape, from, to, () => 0, () => 1, ink[1]);
  band(p, shape, from, to, () => .05, u => .37 + .56*width(u), ink[3]);
  band(p, shape, from, to, u => .12 + .13*(1-u), u => .25 + .51*width(u), ink[4]);
  const entry = Math.max(from, contact - .25), exit = Math.min(to, contact + .26);
  band(p, shape, entry, exit, u => .22*(1-width(u)), u => .22+.63*width(u), ink[5]);
  band(p, shape, contact-.08, contact+.09, u => .18*(1-width(u)), u => .18+.68*width(u), ink[6]);

  // A fork springs from the conducting surface and rejoins it several pixels
  // further round the turn. Orient the fork outward for either blade direction.
  const a = ribbonPoint(shape, contact-.09, .12), b = ribbonPoint(shape, contact+.11, .08);
  const arc = bowed(rng(seed), ...a, ...b, strength, .22, .12);
  for (const path of arc.paths) p.polyline(path.pts, ink[4]);
  const pts = arc.paths[0].pts;
  p.polyline(pts.slice(Math.floor(pts.length*.22), Math.ceil(pts.length*.75)), ink[6]);
  const j = pts[Math.floor(pts.length*.55)];
  const edge = ribbonPoint(shape, contact, 0), inside = ribbonPoint(shape, contact, .6);
  const dx = edge[0]-inside[0], dy = edge[1]-inside[1], len = Math.hypot(dx,dy) || 1;
  const tx = (b[0]-a[0])*.18, ty = (b[1]-a[1])*.18;
  const tip = [j[0]+dx/len*3.5+tx,j[1]+dy/len*3.5+ty];
  p.poly([j,[j[0]+tx,j[1]+ty],tip], ink[4]);
}

export function drawCut(name, index) {
  const frame = createFrame(256,224);
  if (index === 0 || index === 4) return frame;
  const vertical = name === 'down';
  const shape = vertical ? down : side;
  const [x,y] = vertical ? [97,113] : name === 'air' ? [128,89] : [124,91];
  const p = painterFor(frame).place(x,y);
  if (index === 1 && !vertical) {
    // The pulse starts at the extended sword tip in the release pose.
    const leader = [[30,27],[42,23],[40,25],[48,21],[45,26],[35,28],[37,26]];
    p.poly(leader, ink[3]);
    p.poly([[31,27],[42,24],[40,26],[47,22],[43,26]], ink[6]);
  } else if (index === 3) {
    // The remaining charge retreats to one lip and collapses in width.
    const start = vertical ? .59 : .57, end = vertical ? .98 : .97;
    const spread = u => Math.sin(Math.PI*u);
    band(p, shape, start, end, u => .18-.17*spread(u), u => .18+.30*spread(u), ink[2]);
    band(p, shape, start+.05, end-.025, u => .16-.10*spread(u), u => .16+.14*spread(u), ink[4]);
  } else if (index === 1) {
    flash(p, shape, .38, 1, .74, 56, -4);
  } else {
    flash(p, shape, 0, 1, vertical ? .46 : .48, vertical ? 13 : 23, vertical ? -5 : -5);
  }
  return frame;
}
