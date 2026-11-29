// Electric functions copied unchanged from the approved attack-trail-v4-electric/effect.mjs.
// Sprite Fusion lightning, MIT, Copyright (c) 2026 Hugo Duprez.
import {Rng,fit,smooth} from '../../../.local-tools/pixelfx/src/core/index.js';
export function createV4Discharge(onArc) {
const beats = [[0,-.95],[.05,-.40],[.10,.12],[.15,.82],[.20,1.57],[.25,2.83],[.30,3.83]];
function sweepAngle(t) {
  if(t<=0)return beats[0][1];
  for(let i=1;i<beats.length;i++)if(t<=beats[i][0]) {
    const [ta,a]=beats[i-1],[tb,b]=beats[i];return a+(b-a)*(t-ta)/(tb-ta);
  }
  return beats.at(-1)[1];
}
function arcState(t,s={t0:0,a0:-.95,a1:3.83,sweep:.30,hold:.04,trail:.20}) {
  const u=t-s.t0;
  const head=Math.min(s.a1,sweepAngle(u));
  const liveTail=Math.max(s.a0,head-2.65);
  const decay=smooth(s.sweep+s.hold,s.sweep+s.hold+s.trail,u);
  return {u,head,tail:liveTail+(head-liveTail)*decay,decay};
}
function electricStroke(p,pts,C,power,thin=false) {
  for(let i=1;i<pts.length;i++) {
    const a=pts[i-1],b=pts[i];
    if(!thin)p.beam(...a,...b,1.8,C[1]);
    p.line(a[0]+1,a[1],b[0]+1,b[1],C[3]);
    p.line(...a,...b,C[power>.6?6:power>.3?5:3]);
    if(i%3===0)p.glow(...b,3,C[4],.26*power);
  }
}
function drawElectric(p,t,o) {
  if(t<.035 || t>=.56)return;
  const C=fit(o.palette,7),phase=Math.floor(t*20+1e-5),r=new Rng(o.seed+phase*139);
  const s={cx:-4,cy:-26,R:o.radius,sy:.74,rot:0};
  const {head,tail,decay}=arcState(t),span=head-tail,power=1-smooth(.34,.56,t);
  if(span<.12 || power<=0)return;
  // Two short current heads travel in the direction of the slash instead of filling its interior.
  for(let j=0;j<(span>.9?2:1);j++) {
    const end=head-.10-j*.64,start=Math.max(tail+.08,end-(j?.44:.80)*power);
    if(end<=start)continue;
    const pts=[],n=Math.max(3,Math.ceil((end-start)*17));
    for(let k=0;k<=n;k++) {
      const a=start+(end-start)*k/n;
      const rad=s.R-(j?11:6)+r.range(-2.0,2.0);
      pts.push(onArc(s,rad,a));
    }
    electricStroke(p,pts,C,power);
    const m=Math.floor(n*.6),tip=pts[m],a=start+(end-start)*m/n;
    const fork=[tip,onArc(s,s.R-14,a+.06),onArc(s,s.R-18,a+.17),onArc(s,s.R-22,a+.12)];
    if(span>.8)electricStroke(p,fork,C,power*.8,true);
  }
  // A few compact forks leap off the rim, changing their angular kink on each 50ms drawing.
  const count=span>.8?3:1;
  for(let j=0;j<count;j++) {
    const a=head-Math.min(span*.8,.2+j*.62),reach=(6+r.range(0,5))*power;
    const pts=[onArc(s,s.R-1,a),onArc(s,s.R+reach*.45,a-.045),onArc(s,s.R+reach*.65,a+.055),onArc(s,s.R+reach,a+.01)];
    electricStroke(p,pts,C,power,true);
    if(j===0 && phase%2===0) {
      const fork=[pts[2],onArc(s,s.R+reach*.8,a+.12),onArc(s,s.R+reach*.95,a+.17)];
      if(span>.8)electricStroke(p,fork,C,power*.8,true);
    }
  }
}

return {draw:drawElectric,state:arcState};
}
