// Four electrical materials carried by the original forked slash's spine.
import {hex} from '../../.local-tools/pixelfx/src/core/index.js';
import {bake, stroke} from './warden-forked-slash.mjs';

const out = new URL('../../art/warden/discharge-studies/',import.meta.url);
const [indigo, violet, blue, cyan, ice, white, gold, amber] =
  ['#333f96','#8d85fd','#3386de','#32dfea','#a8fff4','#f3fff9','#ffdd90','#cf8d57'].map(hex);

// Parameterize the actual jagged spine by distance. Each style constructs forks
// in this space so a downstroke carries its details *around* the feet.
function along(shape) {
  const path = shape.spine, lengths = [0];
  for (let i=1;i<path.length;i++) {
    lengths.push(lengths.at(-1)+Math.hypot(path[i][0]-path[i-1][0],path[i][1]-path[i-1][1]));
  }
  const vertical = path[0][0] > 0;
  return (fraction,depth=0) => {
    const d = Math.min(1,Math.max(0,fraction))*lengths.at(-1);
    const i = Math.max(1,lengths.findIndex(s=>s>=d)), u = (d-lengths[i-1])/(lengths[i]-lengths[i-1]);
    const x=path[i-1][0]*(1-u)+path[i][0]*u, y=path[i-1][1]*(1-u)+path[i][1]*u;
    const nx=vertical ? x-31 : (x+2)*.38, ny=vertical ? (y-19)*.6 : y-21;
    const n=Math.hypot(nx,ny)||1;
    return [x+depth*nx/n,y+depth*ny/n];
  };
}

function sampled(at,offset,count=37) {
  return Array.from({length:count},(_,i)=>{const t=i/(count-1);return at(t,offset(t));});
}
const bulge = t => Math.sin(Math.PI*t);
const angular = t => 2/Math.PI*Math.asin(Math.sin(t));

function contact(p,[x,y],r,tint) {
  p.glow(x,y,r*2.2,tint,.35);
  p.poly([[x-r,y],[x-1,y-1],[x,y-r],[x+1,y-1],[x+r,y],[x+1,y+1],[x,y+r],[x-1,y+1]],ice);
  p.px(x,y,white);
}

// Fine, repeatedly bifurcating leaders form a comb inside the heavier return stroke.
function dendrite(p,at,k) {
  if(k>=7){
    for(const [a,b,d] of [[0,.34,3],[.45,.84,-5],[.78,1,2]]){
      const elbow=at(a+.08,d);
      p.polyline([at(a),elbow,at(b)],cyan);
      p.line(...elbow,...at(b-.04,d*2),violet);
    }
    return;
  }
  const trunk=sampled(at,t=>bulge(t)*angular(29*t+k*.5)*1.8);
  for (const [a,length,reach] of [[.10,.23,-9],[.30,.24,-13],[.51,.16,7],[.60,.23,-10],[.77,.17,-6]]) {
    const root=at(a), elbow=at(a+length*.38,reach*.62);
    const branch=[root,elbow,at(a+length*.54,reach*.45),at(a+length,reach)];
    stroke(p,branch,1,blue); p.polyline(branch.slice(1),cyan);
    p.polyline([elbow,at(a+length*.45,reach*1.12),at(a+length*.69,reach*1.27)],violet);
    p.line(...branch.at(-1),...at(a+length+.04,reach*.65),ice);
    if (length>.20) p.polyline([branch[2],at(a+length*.77,reach*.12),at(a+length*.88,reach*.23)],blue);
  }
  stroke(p,trunk,2,indigo); stroke(p,trunk,1.25,cyan);
  p.polyline(trunk.slice(11,29),white);
  contact(p,at(.32+.06*(k%3)),2.5,cyan);
}

// Opposite phases trade foreground at each crossing, leaving visible windows between them.
function braid(p,at,k) {
  if(k>=7){
    p.polyline(sampled(at,t=>-4*bulge(t)),violet);
    const uncoiled=sampled(at,t=>3*bulge(t));
    p.polyline(uncoiled.slice(2,16),ice);
    p.polyline(uncoiled.slice(20,34),cyan);
    return;
  }
  const offset=t=>bulge(t)*Math.sin(11.7*t+k*.47)*5.8;
  const near=sampled(at,offset), far=sampled(at,t=>-offset(t));
  stroke(p,far,2.15,indigo); stroke(p,far,1.35,violet);
  stroke(p,near,2.4,blue); stroke(p,near,1.35,ice);
  for(let i=1;i<near.length-1;i++) {
    if(offset(i/36)*offset((i+1)/36)<0) {
      const pass=far.slice(i-1,i+3);
      stroke(p,pass,1.8,indigo); p.polyline(pass,violet);
      p.px(...near[i],white);
    }
  }
  p.polyline([at(.39,2),at(.43,7),at(.46,5),at(.50,8)],cyan);
  const split=sampled((t,d)=>at(.45+t*.31,d),t=>-7*bulge(t)+offset(.45+t*.31));
  p.polyline(split.slice(1,-1),blue);
  p.polyline(near.slice(20,26),white);
}

// Pairs of charged plate faces are separated by air gaps. The arc jumps each gap.
function gap(p,at,k) {
  if(k>=7){
    for(const [a,b] of [[0,.18],[.47,.68],[.89,1]]){
      p.line(...at(a,-2),...at(a,2),gold);
      p.line(...at(a),...at(b),blue);
    }
    p.polyline([at(.68),at(.77,-5),at(.79,-2),at(.89)],ice);
    return;
  }
  const rail=sampled(at,t=>-6*bulge(t)+angular(t*24)*1.4);
  stroke(p,rail,1.25,blue);
  for(const [a,b] of [[0,.22],[.26,.47],[.52,.72],[.76,1]]) {
    const blade=[at(a),at(a+.055,-3),at((a+b)/2,2),at(b,1),at(b,-3)];
    stroke(p,blade,1.65,cyan);
    p.polyline(blade.slice(1,4),ice);
    if(b<1){
      p.line(...at(b,-3),...at(b,4),amber);
      p.line(...at(b+.035,-2),...at(b+.035,4),gold);
      p.polyline([at(b,2),at(b+.02,5+(k%2)*2),at(b+.035,1)],white);
    }
  }
  contact(p,at([.22,.47,.72][k%3],2),3.3,gold);
}

// A translucent ionized wake stretches between one sharp edge and a frayed return.
function veil(p,at,k) {
  if(k>=7){
    for(const t of [0,.36,.72]){
      const fold=[at(t,-1),at(t+.10,-6),at(t+.23,-3),at(t+.16,0)];
      p.poly(fold,violet); p.line(...fold[0],...fold[3],cyan);
    }
    return;
  }
  const rim=sampled(at,t=>1.5*angular(t*32+k*.4));
  const depth=t=>-bulge(t)*(8+4*angular(24*t+k*.9));
  const back=sampled(at,depth);
  p.poly(rim.concat([...back].reverse()),indigo,.65);
  for(const t of [.13,.31,.46,.63,.78]) {
    const fan=[at(t,1),at(t+.02,depth(t)*.6),at(t+.09,depth(t+.09)),at(t+.06,-1)];
    p.poly(fan,blue); p.line(...fan[1],...fan[2],violet);
  }
  stroke(p,back,1,violet); stroke(p,rim,1.7,cyan);
  p.polyline(rim.slice(12,26),white);
  p.polyline([at(.57,1),at(.60,5),at(.63,4),at(.65,7)],ice);
}

// Store light at the pixels the blade has crossed. Each channel cools at its own
// rate so cyan edges, violet folds and warm contacts keep their identity.
function afterglow() {
  let residual;
  const radius = 4;
  const kernel = [];
  for (let y = -radius; y <= radius; y++) {
    for (let x = -radius; x <= radius; x++) {
      const distance = Math.hypot(x,y);
      if (distance < radius) kernel.push([x,y,(1-distance/radius)**2]);
    }
  }
  return (frame, key) => {
    residual ??= new Float32Array(frame.color.length*3);
    for (let i=0; i<residual.length; i+=3) {
      const fade = key >= 10 ? .39 : .70;
      residual[i] *= fade*.91;
      residual[i+1] *= fade*.98;
      residual[i+2] *= fade;
    }
    for (let i=0; i<frame.color.length; i++) {
      const color=frame.color[i], alpha=(color>>>24)/255;
      if (!alpha) continue;
      const x=i%frame.w, y=Math.floor(i/frame.w);
      for (const [dx,dy,weight] of kernel) {
        const px=x+dx, py=y+dy;
        if(px<0 || py<0 || px>=frame.w || py>=frame.h) continue;
        const base=3*(py*frame.w+px), energy=.78*alpha*weight;
        for(let c=0;c<3;c++){
          const deposit=((color>>>(8*c))&255)*energy;
          residual[base+c]=Math.max(residual[base+c],deposit);
        }
      }
    }
    for(let i=0;i<frame.light.length;i++){
      const light=frame.light[i];
      let combined=0;
      for(let c=0;c<3;c++){
        const value=((light>>>(8*c))&255)+residual[3*i+c];
        combined |= Math.min(255,Math.floor(value))<<(8*c);
      }
      frame.light[i]=combined;
    }
  };
}

const designs={dendrite,braid,gap,veil};
// The last two visible cells contain only the cooling wake.
const windows=[[0,0],[0,.12],[0,.25],[0,.76],[0,1],[.15,1],[.48,1],[.66,.98],[.88,.98],[1,1]];
for(const [name,design] of Object.entries(designs)){
  for(const motion of ['ground','air','down']){
    bake(name,(p,shape,k)=>{
      if(k>=9) return;
      const curve=along(shape), [start,end]=windows[k];
      if(k<=2){
        const leader=shape.leader.slice(0,k===1 ? 3 : undefined);
        stroke(p,leader,k===1 ? .65 : 1.15,k===1 ? blue : cyan);
        const [x,y]=leader.at(-1);
        p.polyline([[x,y],[x-2,y-3],[x-5,y-2]],name==='gap' ? gold : violet);
        if(k===2) contact(p,[x,y],2,ice);
        return;
      }
      const strength=Math.min(1,(end-start)*2.2);
      const at=(t,d=0)=>curve(start+(end-start)*t,d*strength);
      if(k===8){
        p.polyline([at(0),at(.35,3),at(.55,1)],blue);
        p.px(...at(.96),cyan);
      }else{
        design(p,at,k);
      }
    },motion,[0,1,2,3,4,5,6,7,8,9,10,11],out,afterglow());
  }
}
