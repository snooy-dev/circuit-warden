import { mkdirSync, writeFileSync } from 'node:fs';
import { createFrame, composite, hex, painterFor } from '../../.local-tools/pixelfx/src/core/index.js';
import { encodePNG } from '../../.local-tools/pixelfx/tools/lib/png.mjs';

const colors = ['#1550a4', '#007fca', '#0dc8ef', '#74f6ff', '#dbffff'].map(hex);
const output = new URL('../../assets/warden-fx/', import.meta.url);
mkdirSync(output, {recursive: true});
const width = 512, height = 448, columns = 5;

// 좌표는 256×224 몸체 셀 기준. 첫 점은 검끝, 이후 점 세 개마다 베지에 곡선 한 구간이다.
// 검날을 따라 모인 전하가 바깥날에서 터지고 안쪽의 가는 가지가 늦게 닫힌다.
const motions = {
  ground: [
    {curve:[[183,98],[216,96],[210,75],[173,77]], width:7,
     wires:[[[154,104],[166,98],[168,101],[184,98],[195,91]]]},
    {curve:[[76,102],[39,109],[154,151],[250,140],[348,130],[333,76],[209,68]], width:15,
     wires:[[[67,109],[87,109],[80,114],[108,120],[103,122],[143,131]],
            [[167,137],[197,122],[188,130],[224,117],[219,123],[263,107],[258,114],[303,106]],
            [[222,120],[233,108],[233,114],[246,107]],
            [[304,91],[282,94],[288,89],[257,84],[264,81],[239,77]]]},
    {curve:[[174,139],[235,154],[304,129],[306,107]], width:4,
     wires:[[[240,140],[256,133],[253,137],[282,125]]]},
  ],
  air: [
    {curve:[[190,93],[222,89],[217,68],[181,67]], width:7,
     wires:[[[161,100],[174,92],[175,96],[190,93],[202,84]]]},
    {curve:[[82,102],[53,126],[196,153],[271,110],[347,74],[308,49],[224,54]], width:15,
     wires:[[[77,110],[96,113],[88,118],[117,120],[111,124],[155,127]],
            [[169,130],[196,110],[189,119],[224,100],[218,109],[253,92],[247,101],[297,80]],
            [[222,103],[235,87],[233,95],[247,85]],
            [[297,65],[278,73],[284,66],[259,68],[266,61],[246,60]]]},
    {curve:[[182,132],[242,135],[301,105],[312,82]], width:4,
     wires:[[[240,125],[260,112],[256,119],[280,105]]]},
  ],
  down: [
    {curve:[[70,102],[39,106],[36,179],[77,211],[89,224],[109,228],[130,229]], width:12,
     wires:[[[101,108],[88,104],[86,107],[70,102],[56,115]],
            [[56,174],[68,184],[64,172],[77,193]]]},
    {curve:[[88,68],[59,25],[48,31],[30,51],[-38,145],[66,339],[192,244]], width:19,
     wires:[[[65,44],[65,58],[59,53],[60,69],[48,80]],
            [[10,130],[33,153],[27,133],[47,163],[43,145],[60,166]],
            [[55,238],[89,248],[77,230],[105,248],[100,235],[133,255],[155,264]],
            [[103,246],[110,226],[113,239],[125,233]]]},
    {curve:[[70,237],[109,272],[165,274],[195,237]], width:6,
     wires:[[[108,255],[124,252],[119,258],[145,254]]]},
  ],
};

function ribbon(painter, {curve, width: thickness}, heat) {
  const edges = [[], [], [], [], []];
  const segments = (curve.length - 1) / 3;
  for (let i = 0; i < segments; i++) {
    const [a,b,c,d] = curve.slice(i*3,i*3+4);
    for (let step = i ? 1 : 0; step <= 48; step++) {
      const t = step/48, u = 1-t;
      const point = axis => u**3*a[axis]+3*u*u*t*b[axis]+3*u*t*t*c[axis]+t**3*d[axis];
      const tangent = axis => u*u*(b[axis]-a[axis])+2*u*t*(c[axis]-b[axis])+t*t*(d[axis]-c[axis]);
      const dx = tangent(0), dy = tangent(1);
      const span = thickness*Math.sin(Math.PI*(i+t)/segments)/Math.hypot(dx,dy);
      for (const [index, amount] of [0,.16,.36,.68,1].entries()) {
        edges[index].push([(point(0)+dy*span*amount)/2,(point(1)-dx*span*amount)/2]);
      }
    }
  }
  // 아주 가는 양 끝도 픽셀 한 줄로 이어 검끝과 방전의 접점을 보존한다.
  painter.polyline(edges[0],colors[heat === 2 ? 3 : 2]);
  const shades = heat === 2 ? [4,3,2,1] : heat === 1 ? [3,2,1,0] : [2,2,1,0];
  for (let band = 3; band >= 0; band--) {
    painter.poly(edges[0].concat(edges[band+1].slice().reverse()),colors[shades[band]]);
  }
}

for (const [name, poses] of Object.entries(motions)) {
  const sheetWidth = columns*width;
  const sheet = new Uint8Array(sheetWidth*height*4);
  for (const [index, pose] of poses.entries()) {
    const frame = createFrame(width/2,height/2);
    const painter = painterFor(frame).place(64,68);
    ribbon(painter,pose,[1,2,0][index]);
    for (const wire of pose.wires) {
      const points = wire.map(([x,y]) => [x/2,y/2]);
      painter.polyline(points,colors[index === 2 ? 1 : 2]);
      painter.polyline(points.slice(1,3),colors[index === 2 ? 2 : 3]);
    }
    const rgba = new Uint8ClampedArray(frame.w*frame.h*4);
    composite(frame,rgba,null);
    for (let y=0; y<height; y++) for (let x=0; x<width; x++) {
      const src = (Math.floor(y/2)*frame.w+Math.floor(x/2))*4;
      sheet.set(rgba.subarray(src,src+4),(y*sheetWidth+(index+1)*width+x)*4);
    }
  }
  writeFileSync(new URL(name+'.png',output),encodePNG(sheetWidth,height,sheet));
}
