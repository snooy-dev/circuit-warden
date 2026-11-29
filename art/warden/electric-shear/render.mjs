import { mkdirSync,writeFileSync } from 'node:fs';
import { dirname,join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { renderFrames,spriteSheet,contactSheet,save,writeVideo } from '../../../.local-tools/pixelfx/tools/lib/fxlib.mjs';
import { encodePNG } from '../../../.local-tools/pixelfx/tools/lib/png.mjs';
import * as mod from './shear.mjs';
const root=dirname(fileURLToPath(import.meta.url));
for(const kind of ['ground','air','down']) {
  const meta={...mod.meta,options:{...mod.meta.options,kind}};
  const fx={id:`shear/${kind}`,meta,mod:{...mod,meta}};
  const r=renderFrames(fx),sheet=spriteSheet(fx,r,kind);
  // spriteSheet의 canvas.paste는 투명 바탕에도 RGB에 알파를 곱한다.
  // straight-alpha PNG에는 원본 RGBA를 그대로 복사해 이중 감쇠를 막는다.
  const {w:sw,h:sh}=sheet.json.meta.size;
  const rgba=new Uint8ClampedArray(sw*sh*4);
  r.frames.forEach((frame,index)=>{
    const dest=sheet.json.frames[index].frame;
    for(let y=0;y<r.h;y++)
      rgba.set(frame.clear.subarray(y*r.w*4,(y+1)*r.w*4),((dest.y+y)*sw+dest.x)*4);
  });
  save(join(root,kind+'.png'),encodePNG(sw,sh,rgba));
  save(join(root,kind+'.json'),JSON.stringify(sheet.json,null,2));
  save(join(root,kind+'-contact.png'),contactSheet(fx,r,{max:8,zoom:2}));
  writeVideo(join(root,kind+'.gif'),r,3,{loops:3});
  const check=join(root,'../../../.local-tools/pixelfx/src/fx/electric-shear');
  mkdirSync(check,{recursive:true});
  writeFileSync(join(check,kind+'.js'),`import * as m from '../../../../../art/warden/electric-shear/shear.mjs';\nexport const meta={...m.meta,options:{...m.meta.options,kind:'${kind}'}};\nexport const draw=m.draw;\n`);
}
