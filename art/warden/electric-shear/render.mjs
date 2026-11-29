import { mkdirSync,writeFileSync } from 'node:fs';
import { dirname,join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { renderFrames,spriteSheet,contactSheet,save,writeVideo } from '../../../.local-tools/pixelfx/tools/lib/fxlib.mjs';
import * as mod from './shear.mjs';
const root=dirname(fileURLToPath(import.meta.url));
for(const kind of ['ground','air','down']) {
  const meta={...mod.meta,options:{...mod.meta.options,kind}};
  const fx={id:`shear/${kind}`,meta,mod:{...mod,meta}};
  const r=renderFrames(fx),sheet=spriteSheet(fx,r,kind);
  save(join(root,kind+'.png'),sheet.png);
  save(join(root,kind+'.json'),JSON.stringify(sheet.json,null,2));
  save(join(root,kind+'-contact.png'),contactSheet(fx,r,{max:8,zoom:2}));
  writeVideo(join(root,kind+'.gif'),r,3,{loops:3});
  const check=join(root,'../../../.local-tools/pixelfx/src/fx/electric-shear');
  mkdirSync(check,{recursive:true});
  writeFileSync(join(check,kind+'.js'),`import * as m from '../../../../../art/warden/electric-shear/shear.mjs';\nexport const meta={...m.meta,options:{...m.meta.options,kind:'${kind}'}};\nexport const draw=m.draw;\n`);
}
