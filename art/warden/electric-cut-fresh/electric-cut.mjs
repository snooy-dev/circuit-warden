// 새로 그린 비대칭 검광. 원본은 곡선 방향만 참조하며 픽셀/마스크를 사용하지 않는다.
import { fit, mix, Rng } from '../../../.local-tools/pixelfx/src/core/index.js';

export const meta = {
  name: 'Warden electric cut', desc: '고정 폭의 넓은 검광을 빛이 훑고 지나가는 전기 베기',
  tags: ['electric', 'slash'], size: [256, 224], origin: [96, 112],
  duration: 0.3, fps: 40, loop: false, bg: 'dark',
  options: { seed: 19, kind: 'ground', palette: ['#153875','#1c6bb9','#228fe1','#40cdec','#9efaff','#f0ffff'] },
};

export function draw(p, t, o) {
  if (t < 0 || t >= 0.125) return;
  const brightness=t<=.05?1:Math.max(0,1-(t-.05)/.075);
  const C = fit(o.palette, 6).map(c=>mix(0xff231711,c,brightness)), down = o.kind === 'down';
  const rot = o.kind === 'air' ? -0.14 : 0;
  const point = (u, depth=0) => {
    const a = down ? -0.18 + u * 3.05 : -1.96 + u * 3.65;
    let x,y;
    if (down) { x = 6 + (62-depth*.72)*Math.cos(a); y = -54+(132-depth)*Math.sin(a); }
    else { x = -8+(92-depth)*Math.cos(a); y = -14+(43-depth*.48)*Math.sin(a); }
    return [x*Math.cos(rot)-y*Math.sin(rot),x*Math.sin(rot)+y*Math.cos(rot)];
  };
  const width = u => Math.pow(Math.sin(Math.PI*u),.9)*(down?43:44);
  const at = (u,v) => point(u,width(u)*v);
  // 넓고 연속된 검광 면. 곡률·폭은 고정하며 빛만 베는 방향으로 이동한다.
  const sweep=Math.min(1,t/.075);
  for(let i=0;i<88;i++) {
    const u=i/88, end=(i+1)/88;
    const pulse=Math.exp(-Math.pow((u-sweep)/.22,2));
    for(let j=0;j<24;j++) {
      const v=j/24, next=(j+1)/24;
      const hot=Math.exp(-Math.pow((v-.18)/.27,2));
      const light=Math.min(1,.15+.65*hot+.16*pulse);
      const color=light<.5?mix(C[1],C[3],light*2):mix(C[3],C[5],(light-.5)*2);
      p.poly([at(u,v),at(end,v),at(end,next),at(u,next)],color,1);
    }
    if(i%4===0) {
      const a=at(u,.12),b=at(Math.min(1,u+4/88),.12);
      p.glowLine(...a,...b,8,C[2],(.24+.12*pulse)*brightness);
    }
  }
  // 검광의 일부 구간에서만 뛰는 짧고 굵은 전류. 전체를 전선으로 둘러싸지 않는다.
  const R=new Rng(o.seed+Math.floor(t/.025)*173);
  for(let j=0;j<2;j++) {
    const start=.13+j*.4+Math.floor(t/.025)*.025;
    const pts=[];
    for(let k=0;k<=6;k++) {
      const u=Math.min(.96,start+k*.025);
      const depth=.55+R.range(-.14,.14);
      pts.push(at(u,depth));
    }
    for(let k=1;k<pts.length;k++) {
      p.glowLine(...pts[k-1],...pts[k],4,C[2],.25*brightness);
      p.beam(...pts[k-1],...pts[k],2.2,C[3],1);
      p.line(...pts[k-1],...pts[k],C[5],1);
    }
  }
}
