import {writeFileSync} from 'node:fs';
import {createFrame,createFx,composite} from '../../.local-tools/pixelfx/src/core/index.js';
import {encodePNG} from '../../.local-tools/pixelfx/tools/lib/png.mjs';
import * as mod from './warden-dash.mjs';
const fx=createFx(mod,{x:184,y:120}),kind=process.argv[2];
for(let i=0;i<25;i++){
 if(i)fx.update(1/60);
 for(const layer of ['back','front']){
  const f=createFrame(416,160);fx.draw(f,layer);
  const rgba=new Uint8ClampedArray(416*160*4);composite(f,rgba,null);
  writeFileSync(new URL(`../../art/warden/dash-runtime/${kind}-${layer}-${String(i).padStart(2,'0')}.png`,import.meta.url),encodePNG(416,160,rgba));
 }
}
