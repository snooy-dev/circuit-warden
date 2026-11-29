// Sprite Fusion / pixelfx MIT lightning renderer and spark flight; Warden-specific pose roots.
import {readFileSync} from 'node:fs';
import {hex} from '../../.local-tools/pixelfx/src/core/index.js';
import {bowed,stroke,rng,flight,spark,VOLT,PLASMA} from '../../.local-tools/pixelfx/src/fx/lightning/_lib.js';
const actors=JSON.parse(readFileSync(process.env.WARDEN_DASH_ACTORS));
export const meta={name:'Warden limb discharge dash',desc:'Pose-attached hand, foot and tail discharges connect to deposited afterimages.',tags:['dash','electric'],size:[416,160],origin:[184,120],duration:.4,fps:60,loop:false,options:{seed:3}};
export const act={target:false,poses:[[0,{lean:7}],[.2,{x:83}],[.4,{x:83}]],hits:[]};
const C=VOLT.map(hex),S=PLASMA.map(hex);
const pose=t=>t<.0302?2:t<.0751?3:t<.122?4:t<.166?5:6;
const anchors={2:[[1,-7],[-8,-2],[-23,-6]],3:[[1,-7],[-8,-2],[-23,-6]],4:[[0,-8],[-8,-2],[-20,-6]],5:[[-1,-11],[-6,-2],[-18,-6]],6:[[-5,-14],[0,-3],[-16,-6]]};
const at=t=>Math.round(415*Math.max(0,Math.min(.2,t)));
function alpha(p,a,fn){const put=p.put,lk=p.lightK;p.put=function(x,y,c,k=1){this.blendPx(x,y,c,k*a)};p.lightK*=a;try{fn()}finally{p.put=put;p.lightK=lk}}
function root(t,j){const [x,y]=anchors[pose(t)][j];return [at(t)+x,y];}
function body(p,t,a){const b=actors[pose(t)];for(let y=0;y<b.h;y++)for(let x=0;x<b.w;x++){const c=b.pixels[y*b.w+x];if(c)p.blend(at(t)+b.x+x,b.y+y,c,a)}}
export function create(o){let t=0;return {update(dt){t+=dt},drawBack(p){
 if(t>=.4)return;
 for(let n=0;n<5;n++){const born=n*.042,age=t-born;if(age>.022&&age<.19)body(p,born,.66*Math.pow(1-age/.19,.85));}
 const fade=t<.2?1:Math.max(0,1-(t-.2)/.13);
 if(fade>0)alpha(p,fade,()=>{
  const now=Math.min(t,.2),stamp=Math.floor(t*60/2);
  for(let j=0;j<3;j++){
   const start=root(now,j),then=Math.max(0,now-[.105,.075,.14][j]),end=root(then,j);
   end[0]-=9;end[1]+=[-13,0,-6][j];
   const b=bowed(rng(o.seed||3,stamp,j+80),...start,...end,[7,4,8][j],j===1?.10:.27,.5);
   stroke(p,b,.85,C,j===2?.54:.43,{light:.36});
  }
 });
 // Short-lived sparks are born at the actual limb position, then travel backwards.
 for(let n=0;n<10;n++)for(let j=0;j<3;j++){
  const born=n*.02,age=t-born;if(age<0||age>.12)continue;
  const r=rng(103,n,j),a=root(born,j),q=flight(...a,-r.range(65,160),r.range(-65,10),age,{g:.1,drag:2.2,floor:-1});
  alpha(p,1-age/.12,()=>spark(p,...q,1-age/.12,S));
 }
},draw(p){
 if(t>=.27)return;
 const now=Math.min(t,.2),fade=t<.2?1:1-(t-.2)/.07;
 alpha(p,fade,()=>{for(let j=0;j<3;j++){
  const [x,y]=root(now,j),b=bowed(rng(19,Math.floor(t*30),j),x,y,x-9,y-3,3,.22,.4);
  stroke(p,b,.85,C,.43,{light:.32});p.glow(x,y,4,C[5],.4);p.px(x,y,C[7]);
 }});
}}}
