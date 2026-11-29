// 새로 그린 비대칭 검광. 원본은 곡선 방향만 참조하며 픽셀/마스크를 사용하지 않는다.
import { fit, mix } from '../../../.local-tools/pixelfx/src/core/index.js';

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
  const fade = Math.min(1,Math.max(0,1-(t-.05)/.075));
  const head = 1;
  // 궤적과 분기 모두 같은 2px 청록 몸통·백색 심·좁은 광륜을 쓴다.
  const current = (a, b) => {
    const [x,y]=a, [xx,yy]=b;
    p.glowLine(x,y,xx,yy,5,C[2],.25*fade);
    p.beam(x,y,xx,yy,2,C[t>.075?2:3],1);
    p.line(x,y,xx,yy,C[t>.075?3:5],1);
  };
  // 검광의 폭·곡률·방전 두께는 고정하고 밝기만 낮춘다. 별도 잔상은 없다.
  if (t < .125) {
    const strength = t < .05 ? 1 : Math.max(0,1-(t-.05)/.075);
    for (let i=0;i<100;i++) {
      const u=i/99;
      if(u>head) continue;
      const width= Math.pow(Math.sin(Math.PI*u),.9)*(down?43:44);
      const a=point(u,0), b=point(Math.min(1,u+.013),0);
      const c=point(u,width), d=point(Math.min(1,u+.013),width);
      p.poly([a,b,d,c],C[strength>.6?2:1],1);
      const mid=point(u,width*.55), mid2=point(Math.min(1,u+.013),width*.55);
      p.poly([a,b,mid2,mid],C[strength>.6?3:2],1);
      const inner=point(u,width*.2), inner2=point(Math.min(1,u+.013),width*.2);
      p.poly([a,b,inner2,inner],C[t<=.05?4:3],1);
      if(i%4===0) {
        const end=point(Math.min(head,u+.04),width*.12);
        const start=point(u,width*.12);
        p.glowLine(...start,...end,7,C[2],.2*strength);
      }
    }
  }
  // 바깥으로 뻗는 가지 대신 검광의 두 경계 사이를 뛰는 짧은 아크.
  // 각 아크는 공간을 유지하며 25ms마다 다음 접점으로 이동한다.
  const phase=Math.floor(t/.025);
  for(let j=0;j<3;j++) {
    const u=.22+j*.23+(phase%3-1)*.035;
    const width=Math.pow(Math.sin(Math.PI*u),.9)*(down?43:44);
    const pts=[point(u,.1*width),point(u+.025,.36*width),
      point(u-.018,.53*width),point(u+.035,.72*width),point(u+.018,.88*width)];
    for(let k=1;k<pts.length;k++) current(pts[k-1],pts[k]);
    const [x,y]=pts[0];
    p.glow(x,y,4,C[3],.25*fade);
  }
}
