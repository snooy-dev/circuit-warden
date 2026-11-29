import { mkdirSync, writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { join, dirname } from 'node:path';
import { renderFrames, contactSheet, spriteSheet, save, writeVideo } from '../../../.local-tools/pixelfx/tools/lib/fxlib.mjs';
import * as mod from './electric-cut.mjs';
const dir=dirname(fileURLToPath(import.meta.url));
for(const kind of ['ground','air','down']) {
  const meta={...mod.meta, name:kind, options:{...mod.meta.options,kind}};
  const fx={id:`warden/${kind}`,meta,mod:{...mod,meta}};
  const r=renderFrames(fx);
  const s=spriteSheet(fx,r,kind);
  save(join(dir,`${kind}.png`),s.png);
  save(join(dir,`${kind}.json`),JSON.stringify(s.json,null,2));
  save(join(dir,`${kind}-contact.png`),contactSheet(fx,r,{max:13,zoom:2,cols:4}));
  writeVideo(join(dir,`${kind}.gif`),r,3,{loops:3});
  const checkDir=join(dir,'../../../.local-tools/pixelfx/src/fx/warden-fresh');
  mkdirSync(checkDir,{recursive:true});
  writeFileSync(join(checkDir,`${kind}.js`),`import * as m from '../../../../../art/warden/electric-cut-fresh/electric-cut.mjs';\nexport const meta={...m.meta,options:{...m.meta.options,kind:'${kind}'}};\nexport const draw=m.draw;\n`);
}
