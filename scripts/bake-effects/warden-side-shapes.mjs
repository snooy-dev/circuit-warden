import { hex } from '../../.local-tools/pixelfx/src/core/index.js';

// 30fps 원본의 첫 검광부터 첫 빈 프레임까지. 같은 지상 잔상은 한 셀로 유지한다.
export const sideDurations = { ground: [33, 100, 34], air: [33, 34, 33, 33, 34] };

const white = hex('#ffffff');
const silver = hex('#ededed');

// 워든 몸체 좌상단 기준 월드 픽셀. 각 행은 직선 끝점 또는 2차 곡선의 제어점과 끝점이다.
function brush(p, path, color = white, alpha = 1) {
  const points = [path[0]];
  for (const segment of path.slice(1)) {
    if (segment.length === 2) {
      points.push(segment);
      continue;
    }
    const [fromX, fromY] = points.at(-1);
    const [controlX, controlY, toX, toY] = segment;
    for (let i = 1; i <= 12; i++) {
      const t = i / 12;
      const u = 1 - t;
      points.push([
        u*u*fromX + 2*u*t*controlX + t*t*toX,
        u*u*fromY + 2*u*t*controlY + t*t*toY,
      ]);
    }
  }
  // 속도선의 면을 끊지 않고 투명도로 식힌다.
  const tint = (color & 0xffffff) | (Math.round(alpha * 255) << 24);
  p.poly(points.map(([x,y]) => [x/2,y/2]), tint);
}

function ground(p, index) {
  if (index === 0) {
    brush(p, [
      [119,45], [163,47,191,57], [232,67,253,87], [267,102,256,114],
      [231,132,184,135], [162,136,140,134], [172,124,183,112],
      [196,97,181,83], [165,71,141,65], [158,66], [140,58,125,56],
      [147,58], [134,49,119,45],
    ]);
  } else if (index === 1) {
    brush(p, [
      [141,135], [169,132,191,121], [213,110], [218,112,217,118],
      [204,128,183,133], [160,138,141,135],
    ], silver, 0.83);
    brush(p, [[230,113], [239,104,250,103], [245,108,230,113]], silver, 0.76);
    brush(p, [[149,134], [176,132,196,123], [211,117], [193,130,171,133]], white);
  }
}

function air(p, index) {
  if (index === 0) {
    brush(p, [
      [125,45], [169,46,204,59], [247,72,259,90], [266,104,250,116],
      [228,130,193,135], [169,139,143,137], [169,127,183,117],
      [202,102,187,88], [173,74,145,66], [161,68], [144,59,126,57],
      [151,60], [137,52,125,51], [146,54], [133,47,125,45],
    ]);
  } else if (index === 1) {
    brush(p, [
      [140,127], [172,125,200,116], [218,110,224,104], [216,99],
      [236,98,247,106], [253,112,234,119], [207,130,176,132],
      [196,127], [166,132,140,127],
    ]);
    brush(p, [[160,137], [186,134,204,128], [194,134,180,136]], silver, 0.85);
  } else if (index === 2) {
    brush(p, [
      [151,133], [174,134,193,129], [205,126,213,122], [212,128,201,131],
      [179,137,151,133],
    ], silver, 0.87);
    brush(p, [[226,119], [234,114,241,113], [236,118,226,119]], silver, 0.72);
  } else if (index === 3) {
    brush(p, [[181,134], [201,129,219,121], [218,127,207,132], [194,137,181,134]], silver, 0.82);
  }
}

export function drawSide(p, name, index) {
  if (name === 'ground') ground(p, index);
  if (name === 'air') air(p, index);
}
