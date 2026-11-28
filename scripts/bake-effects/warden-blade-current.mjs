// Draw the entire sword wake in pixelfx. Points describe its spine in Warden
// pixels, from the entering brush tip to the exit, with a half-width per point.
import { composite, createFrame, hex, painterFor } from '../../.local-tools/pixelfx/src/core/index.js';
import { encodePNG } from '../../.local-tools/pixelfx/tools/lib/png.mjs';

const [motion, step] = process.argv.slice(2);
const phase = Number(step);
const side = [
  [0,0,0],[38,9,3],[78,21,7],[107,36,11],[116,49,14],
  [106,60,15],[81,70,10],[55,76,5],[26,80,0],
];
const down = [
  [123,42,0],[111,76,5],[94,101,10],[76,120,15],[51,127,18],
  [31,115,15],[18,90,10],[13,58,5],[18,4,0],
];
const vertical = motion === 'down';
const spine = vertical ? down : side;
const frame = createFrame(512,448);
if (![2,3,4,5].includes(phase)) throw new Error('Expected a visible blade phase (2–5)');
const origin = vertical ? [195,228] : motion === 'air' ? [255,179] : [248,182];
const p = painterFor(frame).place(...origin);
const [blue, teal, mint, white] = ['#237da7','#33c7d4','#97f3e9','#f1fffa'].map(hex);

// Interpolate position and width together so the travelling pinch and its
// highlight share the same geometry even when the silhouette folds inward.
function sample(t) {
  const u = Math.min(1,Math.max(0,t))*(spine.length-1);
  const i = Math.min(spine.length-2,Math.floor(u)), f = u-i;
  const [a,b,c,d] = [-1,0,1,2].map(j => spine[Math.min(spine.length-1,Math.max(0,i+j))]);
  return b.map((v,k) => .5*(2*v+(c[k]-a[k])*f+
    (2*a[k]-5*v+4*c[k]-d[k])*f*f+(3*v-a[k]-3*c[k]+d[k])*f*f*f));
}
const charge = [.38,.68,.76,.84][phase-2];
const peak = (t,center,width) => Math.max(0,1-Math.abs(t-center)/width);
function point(t, depth) {
  const [x,y,r] = sample(t);
  const before = sample(t-.003), after = sample(t+.003);
  const dx = after[0]-before[0], dy = after[1]-before[1], len = Math.hypot(dx,dy);
  const swelling = peak(t,charge,.18), notch = peak(t,charge+.085,.056);
  const wake = phase===3 ? Math.max(.24,Math.min(1,(t-.08)*2)) : 1;
  const breadth = r*wake*(1+.14*swelling-.40*notch);
  const displacement = -r*.28*swelling + depth*breadth;
  return [x-dy/len*displacement, y+dx/len*displacement];
}
function band(start,end,edges,color) {
  const outer=[], inner=[];
  for (let i=0; i<=80; i++) {
    const u=i/80, t=start+(end-start)*u, [a,b]=edges(t,u);
    outer.push(point(t,a)); inner.push(point(t,b));
  }
  p.poly(outer.concat(inner.reverse()),color);
}
const taper = u => Math.sin(Math.PI*u);
if (phase===2 || phase===3) {
  const start = phase===2 ? 0 : .13;
  const end = phase===2 ? .94 : 1;
  band(start,end,(_,u) => [-taper(u), taper(u)**.38],blue);
  band(start,end,(_,u) => [-.94*taper(u),.72*taper(u)**.38],teal);
  band(start+.025,end-.018,(t,u) => {
    const relief=taper(u)*(.21+.48*peak(t,charge,.31));
    return [-.56*taper(u)-relief*.4,-.56*taper(u)+relief*.6];
  },hex('#68dfdf'));
  // The inner edge divides into two brush tips past the live part of the cut.
  const forkStart=charge+.02, forkEnd=Math.min(.995,charge+.32);
  band(forkStart,forkEnd,(t,u) => {
    const distance=.49+.68*taper(u*.75);
    return [distance-.48*(1-u),distance+.21*taper(u)];
  },teal);
  band(charge-.23,charge+.16,(t,u) => {
    const edge=-.50+.22*Math.sin(u*Math.PI);
    return [edge-.25*taper(u),edge+.37*taper(u)];
  },mint);
} else {
  // The same lip and the smaller fork peel off the body as two cooling hairs.
  const faint = phase===5;
  const start=faint ? .72 : .55, end=faint ? .96 : .995;
  const fade = (hexColor,alpha) => ((hexColor & 0xffffff) | (alpha<<24)) >>> 0;
  band(start,end,(t,u) => [-.72-.18*taper(u),-.72+.18*taper(u)],fade(teal,faint?95:182));
  band(start+.025,end-.035,(t,u) => [-.21-.085*taper(u),-.21+.085*taper(u)],fade(mint,faint?80:155));
}
// One hairline runs through the folded edge. Only its moving contact goes white.
const length = phase<4 ? .14 : phase===4 ? .08 : .034;
const filament = [[-1,-.37],[-.50,-.30],[-.24,-.12],[-.30,-.53],
                  [.16,-.28],[.05,-.64],[.55,-.42],[1,-.55]];
const line=filament.map(([dt,depth])=>point(charge+dt*length,
  phase<4 ? depth : -.72+(depth+.4)*.38));
p.polyline(line,phase<4 ? mint : (teal & 0xffffff) | ((phase===4 ? 200 : 90)<<24));
if (phase<5) p.polyline(line.slice(2,6),white);
if (phase<4) {
  const [x,y] = line[4];
  p.glow(x,y,vertical ? 24 : 18,mint,.45);
}
const rgba = new Uint8ClampedArray(frame.w*frame.h*4);
composite(frame,rgba,null);
process.stdout.write(encodePNG(frame.w,frame.h,rgba));
