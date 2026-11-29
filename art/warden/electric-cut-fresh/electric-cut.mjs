// 새로 그린 비대칭 검광. 원본은 곡선 방향만 참조하며 픽셀/마스크를 사용하지 않는다.
import { fit, mix, Rng } from '../../../.local-tools/pixelfx/src/core/index.js';

export const meta = {
  name: 'Warden electric cut', desc: '청백색 검날이 갈라진 전류로 풀리는 전기 베기',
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
  // 고정 실루엣의 어두운 에너지층. 밝기는 전류와 광륜이 만든다.
  for(let i=0;i<96;i++) {
    const u=i/96, v=(i+1)/96;
    p.poly([at(u,0),at(v,0),at(v,1),at(u,1)],C[0],1);
  }
  const R=new Rng(o.seed+Math.floor(t/.025)*173);
  // 검날을 길게 가로지르는 전류가 갈라졌다 합쳐진다.
  // 바깥 장식 가지나 검광 종료 후 남는 별도 가닥은 그리지 않는다.
  for(let strand=0;strand<3;strand++) {
    const pts=[];
    for(let i=0;i<=28;i++) {
      const u=i/28;
      const f=Math.max(.04,Math.min(.94,.08+strand*.37+R.range(-.085,.085)));
      pts.push(at(u,f));
    }
    for(let i=1;i<pts.length;i++) {
      const a=pts[i-1], b=pts[i];
      p.glowLine(...a,...b,5,C[2],.4*brightness);
      p.glowLine(...a,...b,11,C[2],.22*brightness);
      p.beam(...a,...b,2.2,C[3],1);
      p.line(...a,...b,C[strand===0 || (i+strand)%4!==0?5:4],1);
      if(strand>0 && i%11===strand*2) {
        const c=at(Math.min(1,(i+2)/28),.08+(strand-1)*.37);
        p.glowLine(...b,...c,3,C[2],.2*brightness);
        p.beam(...b,...c,2,C[3],1);
        p.line(...b,...c,C[4],1);
      }
    }
  }
}
