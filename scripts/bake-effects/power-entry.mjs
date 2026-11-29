// pixelfx parry spark spray + tesla-coil strike recipe, fitted to the inlet.
// MIT License, Copyright (c) 2026 Hugo Duprez, https://www.spritefusion.com/pixel-art-vfx/lightning
// Spark spray: https://www.spritefusion.com/pixel-art-vfx/impact (same MIT license).
import assert from 'node:assert/strict';
import { readFileSync, writeFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
const toolkit=pathToFileURL(resolve(process.env.PIXELFX_DIR ?? fileURLToPath(new URL('../../.local-tools/pixelfx/',import.meta.url)))+'/');
const {composite,createFrame,hex,painterFor,Rng,Particles,P}=await import(new URL('src/core/index.js',toolkit));
const {zigzag,stroke,flight,spark}=await import(new URL('src/fx/lightning/_lib.js',toolkit));
const {encodePNG}=await import(new URL('tools/lib/png.mjs',toolkit));
const out=new URL('../../assets/levels/power-supply/',import.meta.url);
const data=JSON.parse(readFileSync(new URL('power-entry.json',out),'utf8'));
const map=JSON.parse(readFileSync(new URL('map.json',out),'utf8'));
const spawn=map.spawns.find(({id})=>id==='start');
const {scale,frameSize:[width,height],pivot,count}=data;
const landingX=(spawn.x-spawn.entry_origin[0])/scale, landingY=(spawn.feet_y-spawn.entry_origin[1])/scale;
const palette=['#172731','#294758','#416880','#628fa7','#87b9d0','#b6dce9','#e0f1f7','#f5fbff'];
// 스파크의 시트 중심과 동일한 월드 원점을 쓴다. 과거의 14px 우측 오프셋은 제거한다.
const C=palette.map(hex),S=[C[7],C[6],C[5],C[3]],sourceX=0;
const impactFrame=data.impactMs/data.durationsMs[0];
assert.equal(impactFrame,4); assert.equal(count,17);
assert(data.durationsMs.every(ms=>ms===20));
function rgbaOf(frame){
  const rgba=new Uint8ClampedArray(frame.w*frame.h*4);
  composite(frame,rgba,null); return rgba;
}
function bake(meta,frames){
  const [w,h]=meta.frameSize,sw=w*meta.columns,sh=h*Math.ceil(meta.count/meta.columns);
  const sheet=new Uint8Array(sw*sh*4);
  frames.forEach((rgba,i)=>{
    for(let x=0;x<w;x++)assert(!rgba[x*4+3]&&!rgba[((h-1)*w+x)*4+3],'상하 잘림');
    for(let y=0;y<h;y++){
      assert(!rgba[y*w*4+3]&&!rgba[((y+1)*w-1)*4+3],'좌우 잘림');
      sheet.set(rgba.subarray(y*w*4,(y+1)*w*4),((Math.floor(i/meta.columns)*h+y)*sw+(i%meta.columns)*w)*4);
    }
  });
  assert(!frames.at(-1).some(Boolean),'마지막 빈 프레임');
  writeFileSync(new URL(meta.file,out),encodePNG(sw,sh,sheet));
}
// Tesla-coil의 계층 분기와 halo/body/core, 감쇠 후 재방전. 펄스 안에서는 경로를 유지한다.
const bolts=[31,79].map(seed=>zigzag(new Rng(seed),sourceX,0,landingX,landingY,.11,.45));
const frames=[]; let connected=0;
for(let i=0;i<count;i++){
  const frame=createFrame(width,height),p=painterFor(frame).place(...pivot),after=i-impactFrame;
  p.lightK=.28;
  if(after>=0&&(after<3||after===4||after===5)){
    const second=after>=4,age=second?after-4:after;
    stroke(p,bolts[second?1:0],[1,.72,.45][age],C,1,{core:1.1,light:.24,hero:age===0});
    connected++;
  }
  if(after>=0&&i<count-1){
    // Tesla-coil의 속도 기반 불꽃과 중력·감쇠를 사용한다.
    const age=after*.02;
    for(let j=0;j<12;j++){
      const r=new Rng(600+j),life=r.range(.1,.22);
      if(age>=life)continue;
      const angle=-Math.PI/2+r.range(-1.25,1.25),speed=r.range(35,105);
      const [x,y,vx,vy]=flight(landingX,landingY-1,Math.cos(angle)*speed,Math.sin(angle)*speed,age,{floor:landingY});
      spark(p,x,y,vx,vy,1-age/life,S);
    }
  }
  const rgba=rgbaOf(frame);
  if(i<impactFrame)assert(!rgba.some(Boolean),'등장 전 방전은 완전히 숨긴다.');
  if(i===impactFrame)for(const[x,y]of[[sourceX,0],[landingX,landingY]])
    assert.equal(rgba[((pivot[1]+y)*width+pivot[0]+x)*4+3],255,'접점');
  frames.push(rgba);
}
assert.equal(connected,5); bake(data,frames);
// pixelfx parry의 불꽃 분사: 서로 다른 속도·수명·지연을 가진 입자가 중력과 저항으로 식는다.
// 접점에 붙어 남는 전기 나뭇가지 대신 금속 접촉에서 튀는 짧은 불꽃만 사용한다.
const r=new Rng(11), hot=['#fffdf3','#fff0c2','#ffe2a0','#ad8151'];
const particles=new Particles({rng:r,sparks:hot});
for(let i=0;i<18;i++){
  const side=i%2?1:-1,angle=-Math.PI/2+side*r.range(.3,1.6),speed=r.range(190,350);
  particles.spawn(P.SPARK,0,0,Math.cos(angle)*speed,Math.sin(angle)*speed,
    r.range(.09,.145),hex(hot[0]),1,i>13?r.range(.008,.025):0);
}
const sparkMeta=JSON.parse(readFileSync(new URL('inlet-spark.json',out),'utf8'));
const times=Array.from({length:9},(_,i)=>i*.022),sparkFrames=[];
let elapsed=0;
for(const t of times){
  while(elapsed<t-1e-8){const dt=Math.min(1/120,t-elapsed);particles.update(dt);elapsed+=dt;}
  const frame=createFrame(96,96),p=painterFor(frame).place(48,48);
  p.lightK=.3;
  particles.draw(p);
  if(t<.044){
    p.circle(0,0,t===0?2:1,hex(hot[0]));
    p.glow(0,0,10,hex(hot[1]),.4*(1-t/.044));
  }
  sparkFrames.push(rgbaOf(frame));
}
assert.equal(sparkFrames[0][(48*96+48)*4+3],255,'스파크 중심과 방전 원점 일치');
bake(sparkMeta,sparkFrames);
console.log('pixelfx spark spray + tesla-coil: shared origin, bounds, endpoints, blank endings passed; metadata unchanged.');
