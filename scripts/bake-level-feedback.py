"""내장 이미지 도구의 먼지·덕트 원화를 게임의 논리 픽셀 크기로 패킹한다."""

from hashlib import sha256
import ast
import json
from pathlib import Path

from PIL import Image, ImageFilter


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'art/levels/layered-source/feedback-dust'
DEST = ROOT / 'assets/levels/layered'


def pack(image, width, colors, *, solid=False):
    bounds = image.getchannel('A').point(lambda a: 255 if a > 24 else 0).getbbox()
    image = image.crop(bounds)
    image = image.resize((width, round(image.height*width/image.width)), Image.Resampling.LANCZOS)
    alpha = image.getchannel('A')
    if solid:
        alpha = alpha.point(lambda a: 255 if a >= 110 else 0)
    rgb = image.convert('RGB').filter(ImageFilter.MedianFilter(3))
    rgb = rgb.quantize(colors=colors, dither=Image.Dither.NONE).convert('RGBA')
    rgb.putalpha(alpha)
    return rgb


def main():
    outputs = []
    sheet = Image.open(SOURCE/'dust-master.png').convert('RGBA')
    w,h = sheet.size
    for i,name in enumerate(('lint-mat','lint-web','lint-clumps','lint-residue')):
        x,y = i%2*w//2, i//2*h//2
        image = pack(sheet.crop((x,y,x+w//2,y+h//2)), 224, 24)
        path = DEST/(name+'.png')
        image.save(path, optimize=True)
        outputs.append(path)
    path = DEST/'cooling/air-guide.png'
    pack(Image.open(SOURCE/'air-guide-master.png').convert('RGBA'), 416, 36, solid=True).save(path, optimize=True)
    outputs.append(path)
    atlas = Image.open(SOURCE/'far-master.png').convert('RGB')
    order = json.loads((SOURCE/'far-order.json').read_text(encoding='utf-8'))
    w,h = atlas.size
    for i,name in enumerate(order):
        path = DEST/(name+'.png')
        size = Image.open(path).size
        x0,x1 = round(i%3*w/3),round((i%3+1)*w/3)
        y0,y1 = round(i//3*h/3),round((i//3+1)*h/3)
        panel = atlas.crop((x0+1,y0+1,x1-1,y1-1)).resize(size,Image.Resampling.LANCZOS)
        panel.filter(ImageFilter.GaussianBlur(.75)).save(path,optimize=True)
        outputs.append(path)
    # 이미지 편집이 아니라 런타임 데칼의 접촉 좌표를 추출한다.
    tree = ast.parse((ROOT/'game/environment_dust.py').read_text(encoding='utf-8'))
    anchors = next(ast.literal_eval(node.value) for node in tree.body
                   if isinstance(node,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='COMPONENT_DUST' for t in node.targets))
    contact = {}
    revised = DEST/'depth-rebuild.provenance.json'
    baked_dust = json.loads(revised.read_text(encoding='utf-8'))['outputs'] if revised.exists() else {}
    for region in ('power','storage','cooling','training'):
        for name,patches in anchors.items():
            path = DEST/region/(name+'.png')
            if not path.exists():
                continue
            if path.relative_to(ROOT).as_posix() in baked_dust:
                # 새 원화에는 실제 어깨·배선에 먼지가 포함되어 있다.
                continue
            image = Image.open(path).convert('RGBA')
            alpha = image.getchannel('A')
            w,h = image.size
            quads = []
            for u,v,span,shape in patches:
                start,end = round(u*w),min(w,round((u+span)*w))
                patch_h = min(span*w*.10,h*.11)
                ideal = round(v*h)
                run = None
                for x in range(start,end):
                    occupied = [y for y in range(h) if alpha.getpixel((x,y)) >= 175]
                    if not occupied:
                        base = None
                    elif v < .62:
                        # 윗면은 실제 윤곽을 따라가므로 핀 간격과 굽은 배선 사이에 떠 있지 않는다.
                        base = occupied[0]
                    else:
                        base = min(occupied,key=lambda y:abs(y-ideal))
                    if base is None:
                        if run:
                            quads.append(run);run=None
                        continue
                    base = round(base/2)*2
                    top,bottom = base-patch_h*.72,base+patch_h*.28
                    quad = [shape,x/w,bottom/h,(x+1)/w,top/h,(x-start)/max(1,end-start),(x+1-start)/max(1,end-start)]
                    if run and run[2]==quad[2] and run[3]==quad[1]:
                        run[3],run[6] = quad[3],quad[6]
                    else:
                        if run:quads.append(run)
                        run=quad
                if run:quads.append(run)
            contact[region+'/'+name] = {'sha256':sha256(path.read_bytes()).hexdigest(),
                                      'quads':[[round(v,6) if isinstance(v,float) else v for v in q] for q in quads]}
    path = DEST/'component-dust.json'
    path.write_text(json.dumps(contact,separators=(',',':'))+'\n',encoding='utf-8')
    outputs.append(path)
    record = {
        'art_source': 'host_image',
        'route': 'image_gen',
        'source_directory': str(SOURCE.relative_to(ROOT)).replace('\\','/'),
        'sources': {p.name: sha256(p.read_bytes()).hexdigest() for p in SOURCE.glob('*') if p.is_file()},
        'packing': '알파 경계 자르기, 비례 축소, 중앙값 필터, 무디더 색상 양자화. 덕트만 이진 알파.',
        'outputs': {str(p.relative_to(ROOT)).replace('\\','/'): sha256(p.read_bytes()).hexdigest() for p in outputs},
    }
    (DEST/'feedback-dust.provenance.json').write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'outputs':len(outputs),'art_source':'host_image'}))


if __name__ == '__main__':
    main()
