// 새로 그린 비대칭 검광. 원본은 곡선 방향만 참조하며 픽셀/마스크를 사용하지 않는다.
import { fit, Rng } from '../../../.local-tools/pixelfx/src/core/index.js';

export const meta = {
  name: 'Warden electric cut', desc: '청백색 검날이 갈라진 전류로 풀리는 전기 베기',
  tags: ['electric', 'slash'], size: [256, 224], origin: [96, 112],
  duration: 0.3, fps: 40, loop: false, bg: 'dark',
  options: { seed: 19, kind: 'ground', palette: ['#153875','#1c6bb9','#228fe1','#40cdec','#9efaff','#f0ffff'] },
};

export function draw(p, t, o) {
  if (t < 0 || t >= 0.3) return;
  const C = fit(o.palette, 6), down = o.kind === 'down';
  const rot = o.kind === 'air' ? -0.14 : 0;
  const point = (u, depth=0) => {
    const a = down ? -0.18 + u * 3.05 : -1.96 + u * 3.65;
    let x,y;
    if (down) { x = 6 + (62-depth*.72)*Math.cos(a); y = -54+(132-depth)*Math.sin(a); }
    else { x = -8+(92-depth)*Math.cos(a); y = -14+(43-depth*.48)*Math.sin(a); }
    return [x*Math.cos(rot)-y*Math.sin(rot),x*Math.sin(rot)+y*Math.cos(rot)];
  };
  const fade = Math.max(0,1-(t-.08)/.22);
  const head = Math.min(1,.14+t/.045);
  // 궤적과 분기 모두 같은 2px 청록 몸통·백색 심·좁은 광륜을 쓴다.
  const current = (a, b) => {
    const [x,y]=a, [xx,yy]=b;
    p.glowLine(x,y,xx,yy,8,C[2],.75*fade);
    p.beam(x,y,xx,yy,2*Math.min(1,fade*2),C[t>.24?0:t>.2?2:3],1);
    p.line(x,y,xx,yy,C[t>.24?1:t>.18?3:5],1);
  };
  // 넓은 날은 2프레임만 유지하고 전류 가닥을 남긴다.
  if (t < .125) {
    const strength = t < .05 ? 1 : Math.max(0,1-(t-.05)/.075);
    for (let i=0;i<100;i++) {
      const u=i/99;
      if(u>head) continue;
      const width= Math.pow(Math.sin(Math.PI*u),.9)*(down?43:44)*strength;
      const a=point(u,0), b=point(Math.min(1,u+.013),0);
      const c=point(u,width), d=point(Math.min(1,u+.013),width);
      p.poly([a,b,d,c],C[strength>.6?3:2],1);
      const mid=point(u,width*.7), mid2=point(Math.min(1,u+.013),width*.7);
      p.poly([a,b,mid2,mid],C[strength>.6?4:3],1);
      const inner=point(u,width*.32), inner2=point(Math.min(1,u+.013),width*.32);
      p.poly([a,b,inner2,inner],C[t<=.05?5:4],1);
      if(i%4===0) {
        const end=point(Math.min(head,u+.04),width*.12);
        const start=point(u,width*.12);
        p.glowLine(...start,...end,13,C[2],.6*strength);
      }
    }
  }
  const R=new Rng(o.seed+Math.floor(t/.05)*47);
  for(let strand=0;strand<2;strand++) {
    const pts=[];
    for(let i=0;i<=28;i++) {
      const u=i/28;
      const base=point(u,strand*9+R.range(-3,3));
      pts.push(base);
    }
    for(let i=1;i<pts.length;i++) {
      const u=i/28;
      if(u>head || (t>.1 && ((i+strand*3)%9 < (t-.1)*48))) continue;
      current(pts[i-1],pts[i]);
    }
  }
  // 방사상의 균일한 별 대신 곡선에 붙은 비대칭 분기 방전.
  for(let j=0;j<7;j++) {
    const u=.12+j*.12;
    if(u>head || t>.23+j*.006) continue;
    const [x,y]=point(u,3);
    const normal=down?u*Math.PI:u*3.65-1.96;
    const len=(10+j%3*7)*fade;
    const pts=[[x,y]];
    for(let k=1;k<=4;k++) {
      const f=k/4, jag=k===4?0:R.range(-5,5);
      pts.push([x+Math.cos(normal)*len*f-Math.sin(normal)*jag,y+Math.sin(normal)*len*f+Math.cos(normal)*jag]);
    }
    for(let k=1;k<pts.length;k++) current(pts[k-1],pts[k]);
  }
}
