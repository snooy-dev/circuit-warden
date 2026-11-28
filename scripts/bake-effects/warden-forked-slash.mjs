// Bake a pose-locked Warden study directly from electric strokes in pixelfx.
import {mkdirSync, writeFileSync} from 'node:fs';
import {pathToFileURL} from 'node:url';
import {createFrame, composite, hex, painterFor} from '../../.local-tools/pixelfx/src/core/index.js';
import {encodePNG} from '../../.local-tools/pixelfx/tools/lib/png.mjs';

const output = new URL('../../art/warden/forked-slash/', import.meta.url);
const [blue, cobalt, aqua, mint, hot] =
  ['#354bb4', '#267dda', '#1ddce9', '#95ffef', '#effff4'].map(hex);

// Coordinates follow the discharge from the entry tip to the exit tip.
// Each return path leaves a gap in the arc and meets the main stroke again.
const side = {
  spine: [[0,0],[17,4],[30,9],[27,6],[47,13],[51,18],[58,18],[64,22],[63,27],[54,31],[55,33],[38,38],[19,42],[9,43]],
  fork: [[21,6],[34,12],[31,12],[43,18],[47,24],[54,24],[48,30],[36,36],[40,33],[23,41]],
  edge: [[37,9],[48,10],[54,16],[59,14],[65,21],[64,24]],
  join: [58,18],
  branch: [[53,16],[52,12],[48,13],[44,8]],
  ember: [[47,36],[42,40],[39,40]],
  leader: [[26,25],[34,23],[33,25],[43,19],[41,22],[48,19]],
  tail: [[56,28],[49,34],[46,32],[38,37],[28,38],[16,43]],
};
const down = {
  spine: [[61,20],[58,37],[55,43],[56,39],[50,54],[45,55],[44,61],[34,67],[29,72],[18,69],[16,63],[11,61],[6,48],[7,37],[4,41],[5,23],[10,2]],
  fork: [[56,39],[51,45],[48,43],[44,52],[34,57],[33,61],[23,62],[18,58],[15,58],[10,47],[8,38]],
  edge: [[44,61],[41,70],[34,71],[32,75],[24,74],[18,69]],
  join: [44,61],
  branch: [[41,69],[45,71],[47,67],[52,68]],
  ember: [[9,56],[5,54],[4,51]],
  leader: [[59,18],[58,30],[55,28],[54,39],[51,43]],
  tail: [[18,66],[12,60],[12,55],[6,48],[7,37],[5,39],[7,24]],
};

// Taper both ends. Varying the stroke width keeps the branching current legible at 1x.
export function stroke(p, path, width, color) {
  const left = [], right = [];
  for (let i = 0; i < path.length; i++) {
    const [x,y] = path[i];
    const before = path[Math.max(0,i-1)], after = path[Math.min(path.length-1,i+1)];
    const dx = after[0]-before[0], dy = after[1]-before[1];
    const radius = width * Math.sin(Math.PI*i/(path.length-1)) ** .65 / (Math.hypot(dx,dy) || 1);
    left.push([x-dy*radius,y+dx*radius]);
    right.push([x+dy*radius,y-dx*radius]);
  }
  p.poly(left.concat(right.reverse()), color);
  p.polyline(path, color);
}

function forked(p, shape, pose) {
  if (pose === 1) {
    stroke(p,shape.leader,1.15,aqua);
    p.polyline(shape.leader.slice(-3),hot);
  } else if (pose === 2) {
    stroke(p,shape.edge,1,cobalt);
    p.polyline(shape.branch,aqua);
    stroke(p,shape.fork,2,cobalt);
    stroke(p,shape.fork.slice(2,-1),1,aqua);
    stroke(p,shape.spine,2.9,blue);
    stroke(p,shape.spine,2.1,aqua);
    stroke(p,shape.spine.slice(3,-2),1.4,mint);
    p.polyline(shape.spine.slice(5,10),hot);
    const [x,y] = shape.join;
    p.glow(x,y,6,aqua,.28);
    p.poly([[x-3,y],[x-1,y-1],[x,y-4],[x+1,y-1],[x+3,y],[x+1,y+1],[x,y+3],[x-1,y+1]],hot);
  } else if (pose === 3) {
    const trail = shape.tail;
    stroke(p,trail.slice(0,4),1.1,cobalt);
    p.polyline(trail.slice(1,3),aqua);
    stroke(p,trail.slice(4),.65,mint);
    p.polyline(shape.ember,blue);
  }
}

// Position across a curved electric field. The normal points out of the swing.
function field(shape, t, offset = 0) {
  const vertical = shape === down;
  const a = vertical ? .15 + t*3.13 : -1.45 + t*2.94;
  const x = vertical ? 33 + 28*Math.cos(a) : -5 + 67*Math.cos(a);
  const y = vertical ? 14 + 55*Math.sin(a) : 21 + 22*Math.sin(a);
  return [x + offset*Math.cos(a), y + offset*Math.sin(a)];
}

function arc(shape, start, end, offset) {
  return Array.from({length:25}, (_,i) => field(shape,start+(end-start)*i/24,offset(i/24)));
}

// Copper-like right-angle tracks, via pads and a travelling luminous contact.
function circuit(p, shape, pose) {
  const trace = shape === down
    ? [[61,19],[61,37],[53,45],[53,51],[34,70],[22,70],[10,58],[10,48],[5,43],[5,18],[10,5]]
    : [[3,1],[16,1],[29,9],[40,9],[52,17],[58,17],[64,23],[64,26],[54,36],[42,36],[29,42],[9,42]];
  if (pose === 1) {
    p.polyline(shape.leader,cobalt);
    const [x,y] = shape.leader.at(-1);
    p.rect(x-1,y-1,3,3,mint);
    return;
  }
  const points = pose === 2 ? trace : trace.slice(-4);
  stroke(p,points,1.5,blue);
  p.polyline(points,aqua);
  if (pose === 2) {
    const inner = shape === down ? [[54,43],[47,43],[47,48],[33,62],[23,62],[13,52]]
                                  : [[29,9],[38,15],[44,15],[52,23],[52,27],[44,31],[36,31]];
    p.polyline(inner,mint);
  }
  const pads = pose === 2 ? [3,6,9] : [1];
  for (const i of pads) {
    const [x,y] = points[i];
    p.rect(x-2,y-2,5,5,cobalt);
    p.rect(x-1,y-1,3,3,aqua);
    p.px(x,y,i === 6 ? hot : blue);
  }
}

// Three smooth field lines pinch together at the ends and bow apart at the turn.
function flux(p, shape, pose) {
  const end = pose === 1 ? .31 : .99, start = pose === 3 ? .64 : .01;
  for (const [offset,width,color] of [[-9,1.5,blue],[-4,2.2,cobalt],[1,1.6,aqua]]) {
    const line = arc(shape,start,end,u => offset*Math.sin(Math.PI*u));
    stroke(p,line,pose === 3 ? .6 : width,color);
  }
  if (pose === 2) {
    const twist = arc(shape,.22,.84,u => -4+5*Math.sin(2*Math.PI*u));
    stroke(p,twist,1,mint);
    p.polyline(twist.slice(5,12),hot);
  }
}

// Overload fractures the edge into broad facets with bright shear faces.
function overload(p, shape, pose) {
  const sections = pose === 2 ? [[0,.21,3],[.24,.42,7],[.44,.64,13],[.67,.83,9],[.86,1,4]]
                              : pose === 1 ? [[.03,.29,3]] : [[.72,.82,3],[.86,.96,2]];
  for (const [a,b,w] of sections) {
    const tip = field(shape,b), root = field(shape,a,-2);
    const rim = field(shape,a+(b-a)*.48,w*.33);
    const split = field(shape,a+(b-a)*.62,-w);
    p.poly([root,rim,tip,split],cobalt);
    p.poly([root,rim,tip,field(shape,(a+b)/2,-w*.38)],aqua);
    p.line(...rim,...tip,pose === 2 ? hot : mint);
  }
  if (pose === 2) {
    for (const t of [.33,.55,.72]) {
      p.poly([field(shape,t,3),field(shape,t+.04,6),field(shape,t+.105,8)],mint);
    }
  }
}

// Isolated charge fronts run across the wake like a train of oscillations.
function pulses(p, shape, pose) {
  const ticks = pose === 1 ? [.05,.15,.25] : pose === 2
    ? [.02,.11,.20,.29,.38,.47,.56,.65,.74,.83,.92] : [.71,.82,.93];
  for (const t of ticks) {
    const amplitude = (pose === 2 ? 7 : 3)*Math.sin(Math.PI*t);
    const path = [field(shape,t,-1),field(shape,t+.026,-1-amplitude),
                  field(shape,t+.052,1+amplitude*.46),field(shape,t+.078,-1)];
    stroke(p,path,1.35,cobalt);
    p.polyline(path.slice(1),t > .38 && t < .72 ? mint : aqua);
    if (pose === 2 && t > .45 && t < .7) p.line(...path[1],...path[2],hot);
  }
}

const styles = {forked,circuit,flux,overload,pulses};
export function bake(style, draw, motion, keys = [0,1,2,3,4], root = output, finishFrame) {
  const directory = new URL(style+'/',root);
  mkdirSync(directory,{recursive:true});
  const width = 512, height = 448, columns = keys.length;
  const sheet = new Uint8Array(width*columns*height*4);
  for (let pose = 1; pose < columns-1; pose++) {
    const frame = createFrame(width/2,height/2);
    const downwards = motion === 'down';
    const anchor = downwards ? [97,113] : motion === 'air' ? [128,89] : [124,91];
    const p = painterFor(frame).place(...anchor,false,motion === 'air' ? -.065 : 0);
    draw(p,downwards ? down : side,keys[pose]);
    finishFrame?.(frame, keys[pose]);
    const rgba = new Uint8ClampedArray(frame.w*frame.h*4);
    composite(frame,rgba,null);
    for (let y = 0; y < height; y++) for (let x = 0; x < width; x++) {
      const src = 4*(Math.floor(y/2)*frame.w + Math.floor(x/2));
      sheet.set(rgba.subarray(src,src+4),4*(y*width*columns + pose*width+x));
    }
  }
  writeFileSync(new URL(motion+'.png',directory),encodePNG(width*columns,height,sheet));
}
if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  for (const [style,draw] of Object.entries(styles)) {
    for (const motion of ['ground','air','down']) bake(style,draw,motion);
  }
}
