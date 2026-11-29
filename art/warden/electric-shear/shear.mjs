import { noise2, fit, mix } from '../../../.local-tools/pixelfx/src/core/index.js';

export const meta = {
  name:'Warden electric shear', desc:'넓은 곡면 전체가 전리되며 한 방향으로 터지는 전기 검광',
  tags:['electric','slash'], size:[256,224], origin:[100,112], duration:.175, fps:40, loop:false, bg:'dark',
  options:{kind:'ground',seed:37,palette:['#123265','#1764b5','#219fe7','#48dbff','#a4f4ff','#f3ffff']},
};
const bez=(p,t)=>{
  const s=1-t;
  return [0,1].map(k=>s*s*s*p[0][k]+3*s*s*t*p[1][k]+3*s*t*t*p[2][k]+t*t*t*p[3][k]);
};
const maps=new Map();
function field(kind) {
  if(maps.has(kind)) return maps.get(kind);
  const down=kind==='down';
  const outer=down?[[58,-88],[96,120],[-85,126],[-57,-36]]:[[-52,-44],[135,-40],[124,46],[-30,46]];
  const inner=down?[[58,-88],[50,66],[-44,73],[-57,-36]]:[[-52,-44],[70,-26],[68,22],[-30,46]];
  const verts=[];
  for(let i=0;i<=96;i++) {
    const u=i/96,a=bez(outer,u),b=bez(inner,u);
    verts.push([a,b].map((q,v)=>{
      let [x,y]=q;
      if(down)y*=.9;
      if(kind==='air') [x,y]=[x*.99+y*.14,-x*.14+y*.99];
      return {x,y,u,v};
    }));
  }
  const pixels=new Map();
  function tri(a,b,c) {
    const den=(b.y-c.y)*(a.x-c.x)+(c.x-b.x)*(a.y-c.y);
    if(Math.abs(den)<1e-8)return;
    for(let y=Math.floor(Math.min(a.y,b.y,c.y));y<=Math.ceil(Math.max(a.y,b.y,c.y));y++)
      for(let x=Math.floor(Math.min(a.x,b.x,c.x));x<=Math.ceil(Math.max(a.x,b.x,c.x));x++) {
        const aa=((b.y-c.y)*(x+.5-c.x)+(c.x-b.x)*(y+.5-c.y))/den;
        const bb=((c.y-a.y)*(x+.5-c.x)+(a.x-c.x)*(y+.5-c.y))/den,cc=1-aa-bb;
        if(Math.min(aa,bb,cc)<0)continue;
        pixels.set(`${x},${y}`,{x,y,u:aa*a.u+bb*b.u+cc*c.u,v:aa*a.v+bb*b.v+cc*c.v});
      }
  }
  for(let i=0;i<96;i++) {
    const [a,b]=verts[i],[c,d]=verts[i+1];tri(a,c,b);tri(b,c,d);
  }
  const result={pixels:[...pixels.values()],verts};maps.set(kind,result);return result;
}
export function draw(p,t,o) {
  if(t<0||t>=.175)return;
  const C=fit(o.palette,6),F=field(o.kind),frame=Math.floor(t*40);
  const power=[.62,1,.93,.68,.42,.18,.05][frame]??0;
  if(!power)return;
  // 전류를 선으로 얹지 않는다. 전리된 면 자체의 밀도·발광을 계산한다.
  for(const q of F.pixels) {
    const {x,y,u,v}=q;
    const flow=u*11-t*30;
    const warp=noise2(flow*.6,v*2,o.seed)*.9;
    const charge=noise2(flow+warp,v*5+noise2(flow,v,o.seed+3),o.seed+11);
    const fine=noise2(flow*2.8,v*10,o.seed+9)*.24;
    const ridge=Math.exp(-Math.pow((charge+fine)/.16,2));
    const bed=.23+.24*(1-v)+.17*noise2(flow*.8,v*2,o.seed+5);
    const energy=Math.min(1,bed+ridge*.82);
    const color=energy<.5?mix(C[1],C[3],energy*2):mix(C[3],C[5],(energy-.5)*2);
    p.blend(x,y,color,power);
    p.light(x,y,C[2],ridge*.45*power);
  }
  // 별도 테두리 선 없이 고정 윤곽에 좁은 청색 광륜만 더한다.
  for(let i=1;i<96;i+=4) {
    const a=F.verts[i][0],b=F.verts[Math.min(96,i+4)][0];
    p.glowLine(a.x,a.y,b.x,b.y,7,C[2],.28*power);
  }
}
