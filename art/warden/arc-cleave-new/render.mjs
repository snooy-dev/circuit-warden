import { writeFileSync,mkdirSync } from 'node:fs';
import { join,dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
import { renderFrames,spriteSheet,contactSheet,save } from '../../../.local-tools/pixelfx/tools/lib/fxlib.mjs';
import { encodePNG } from '../../../.local-tools/pixelfx/tools/lib/png.mjs';
import * as source from './cleave.mjs';
const root=dirname(fileURLToPath(import.meta.url));
for(const draft of ['a','c'])for(const kind of ['ground','air','down']){
 const name=draft+'-'+kind,meta={...source.meta,options:{...source.meta.options,kind,draft}};
 const fx={id:'cleave/'+name,meta,mod:{...source,meta}},r=renderFrames(fx),s=spriteSheet(fx,r,name);
 const {w,h}=s.json.meta.size,bytes=new Uint8ClampedArray(w*h*4);
 r.frames.forEach((f,i)=>{const d=s.json.frames[i].frame;for(let y=0;y<r.h;y++)bytes.set(f.clear.subarray(y*r.w*4,(y+1)*r.w*4),((d.y+y)*w+d.x)*4);});
 save(join(root,name+'.png'),encodePNG(w,h,bytes));
 save(join(root,name+'.json'),JSON.stringify(s.json,null,2));
 save(join(root,name+'-contact.png'),contactSheet(fx,r,{max:7,zoom:1}));
 const checks=join(root,'../../../.local-tools/pixelfx/src/fx/arc-cleave-new');mkdirSync(checks,{recursive:true});
 writeFileSync(join(checks,name+'.js'),`import * as m from '../../../../../art/warden/arc-cleave-new/cleave.mjs';export const meta={...m.meta,options:{...m.meta.options,kind:'${kind}',draft:'${draft}'}};export const draw=m.draw;export const create=m.create;`);
}
