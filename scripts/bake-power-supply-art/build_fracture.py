"""부품 실장 위치, 공극 윤곽, 충돌면에서 전원공급장치 레벨을 굽는다."""
import hashlib
import json
from math import atan2, degrees, hypot
from pathlib import Path

from PIL import Image, ImageOps, ImageDraw, ImageEnhance, ImageFilter

from case_layout import CHARGE_PADS, ENEMIES, LEDGES, PART_PLACEMENTS, PORTS, ROOMS, SIZE, STATIONS, bounds, geometry

ROOT = Path(__file__).resolve().parents[2]
LEVEL = ROOT / 'assets/levels/power-supply'
OUT = LEVEL / 'fracture'
SOURCE = ROOT / 'art/levels/power-supply/case-source'
OLD_ART = ROOT / 'art/levels/power-supply/fracture-source'
COMPONENTS = ('shroud', 'baffle', 'emi-block', 'electrolytic', 'transformer-block', 'toroid',
              'heatsink-block', 'harness-bend', 'daughter', 'bus', 'standoff', 'modular')
SURFACES = ('card', 'fin', 'rim', 'guide', 'rail', 'flange')
MATERIALS = {'rim': ('intake','rift','earth'), 'fin': ('load-test-chamber','kiln'),
             'guide': ('needle','pocket','output-terminal'), 'rail': ('braid','sump'),
             'flange': ('ring','spindle','crown','core')}


def atlas(file, names, columns, rows):
    sheet = Image.open(file).convert('RGBA')
    sprites = {}
    for i, name in enumerate(names):
        col, row = i % columns, i // columns
        cell = sheet.crop((col*sheet.width//columns, row*sheet.height//rows,
                           (col+1)*sheet.width//columns, (row+1)*sheet.height//rows))
        alpha = cell.getchannel('A').point(lambda a: 255 if a >= 174 else 0)
        cell.putalpha(alpha)
        sprites[name] = cell.crop(alpha.getbbox())
    return sprites


def sized(image, size, light):
    im = image.resize(size, Image.Resampling.BOX)
    rgb = ImageEnhance.Brightness(im.convert('RGB')).enhance(light)
    result = rgb.quantize(72, dither=Image.Dither.NONE).convert('RGBA')
    result.putalpha(im.getchannel('A'))
    return result


def xywh(rect):
    a,b,c,d = rect
    return [a,b,c-a,d-b]


MOUNT = {'rim': 'girder', 'guide': 'girder', 'rail': 'standoff', 'card': 'standoff',
         'fin': 'girder', 'flange': 'standoff'}


def cable_run(source):
    # 배선 묶음 원화의 단면을 연속된 경로에 감아 세 방이 같은 선을 공유한다.
    points = [(6480,910),(6810,944),(7040,1000),(7080,1100),(7200,1190),
              (7320,1250),(7360,1340),(7500,1400),(7540,1490),(7660,1550),
              (7710,1650),(7740,1740),(7670,1800),(7240,1810),(7140,1860),(6830,1940)]
    origin = 6420, 854
    layer = Image.new('RGBA',(710,590))
    strip = sized(source,(128,128),.73)
    points = [points[0], *points, points[-1]]
    for a,b,c,d in zip(points, points[1:], points[2:], points[3:]):
        steps = max(2,round(hypot(c[0]-b[0],c[1]-b[1])/2))
        prev = b
        for i in range(1,steps+1):
            t = i/steps
            x,y = (.5*(2*v+(-u+w)*t+(2*u-5*v+4*w-z)*t*t+
                     (-u+3*v-3*w+z)*t*t*t) for u,v,w,z in zip(a,b,c,d))
            row = 77 + round(4*t)
            band = strip.crop((0,row,128,row+1))
            sample = band.crop(band.getchannel('A').getbbox()).resize((28,4))
            angle = 90-degrees(atan2(y-prev[1],x-prev[0]))
            sample = sample.rotate(angle,Image.Resampling.BICUBIC,expand=True)
            layer.alpha_composite(sample,(round((x-origin[0])/2-sample.width/2),
                                          round((y-origin[1])/2-sample.height/2)))
            prev = x,y
    return origin,layer


def bake_room(key, terrain, parts, rear, chassis, cable):
    label, lobes = ROOMS[key]
    left,top,right,bottom = bounds(lobes)
    room_box = left,top,right,bottom
    left,top,right,bottom = left-272,top-224,right+272,bottom+224
    size = ((right-left)//2, (bottom-top)//2)
    panel = Image.new('RGBA', size, (15,21,24,255))
    void = Image.new('L', size)
    pen = ImageDraw.Draw(void)
    for a,b,c,d in lobes:
        pen.rectangle(((a-left)//2,(b-top)//2,(c-left)//2-1,(d-top)//2-1), fill=255)
    # 타공판은 섀시 좌표에, 중경 부품은 각 체결점에 고정한다.
    backing = Image.new('RGBA', size)
    for x in range(-(left//2 % rear.width),size[0],rear.width):
        for y in range(-(top//2 % rear.height),size[1],rear.height):
            backing.paste(rear,(x,y))
    # 방 바깥의 단면도 케이스에 붙어 있다. 개구부 립 주변의 재질만 빛을 받는다.
    for x in range(-(left//2 % chassis.width),size[0],chassis.width):
        for y in range(-(top//2 % chassis.height),size[1],chassis.height):
            panel.paste(chassis,(x,y))
    panel.paste(backing,(0,0),void)
    material = next((name for name, keys in MATERIALS.items() if key in keys),'card')
    pen = ImageDraw.Draw(panel)
    for x,y,w in LEDGES.get(key,()):
        # 발판을 바닥이나 뒷판에 고정하는 지지대와 리벳. 수직 연결부는 공통 고정 축을 쓴다.
        px,py=(x-left)//2,(y-top)//2
        foot = min(68, max(24,w//4))
        if material in ('rim','flange','fin'):
            axis = {'rift':2040,'core':4320,'kiln':6150}.get(key,x+w//2)
            fx=(axis-left)//2
            pen.line((px+8,py+4,fx,py+foot),fill='#364141',width=4)
            pen.line((fx,py+foot,fx,py+foot+12),fill='#697071',width=3)
        else:
            fx=px+min(24,w//4)
            mount=sized(parts[MOUNT[material]],(10,foot),.52)
            panel.alpha_composite(mount,(fx,py+3))
        pen.ellipse((fx-3,py+foot-3,fx+3,py+foot+3),fill='#333e3d',outline='#858773')
    if key=='intake':
        for wx in (234,656):
            panel.alpha_composite(sized(parts['girder'],(12,68),.75),((wx-left)//2,(1220-top)//2))

    for name,x,y,w,h in PART_PLACEMENTS[key]:
        sprite = sized(parts[name],(w//2,h//2),.65 if name!='shroud' else .84)
        panel.alpha_composite(sprite,((x-left)//2,(y-top)//2))
    if key in ('balcony','needle','pocket'):
        (wx,wy),wires = cable
        panel.alpha_composite(wires,((wx-left)//2,(wy-top)//2))
    if key == 'intake':
        wire = sized(Image.open(OUT/'wire.png'),(26,102),.9)
        panel.alpha_composite(wire,((460-left)//2-13,(936-top)//2-102))
    pen = ImageDraw.Draw(panel)
    for x,y,w,h in terrain:
        px,py=(x-left)//2,(y-top)//2
        if h>w:
            block=sized(parts['girder'],(max(1,w//2),max(1,min(90,h//2))),.67)
            for j in range(0,h//2,block.height):
                panel.alpha_composite(block.crop((0,0,block.width,min(h//2-j,block.height))),(px,py+j))
        else:
            block=sized(parts[material],(max(1,min(240,w//2)),max(1,h//2)),.95)
            for j in range(0,w//2,block.width):
                panel.alpha_composite(block.crop((0,0,min(block.width,w//2-j),block.height)),(px+j,py))
            pen.line((px,py,px+w//2-1,py), fill='#a5ad9a' if material!='rail' else '#c79a73')
    # 조작 영역 밖의 실물 단면은 캐릭터와 이웃 방 소품 앞에 합성한다.
    edge = void.filter(ImageFilter.GaussianBlur(36))
    shade = edge.point(lambda a: min(255, 88 + a))
    casing = Image.composite(panel,ImageEnhance.Brightness(panel).enhance(.51),shade)
    casing.putalpha(ImageOps.invert(void))
    casing.save(OUT/f'case-{key}.png', optimize=True)
    panel.putalpha(void)
    x,y,r,b = room_box
    panel.crop(((x-left)//2,(y-top)//2,(r-left)//2,(b-top)//2)).save(OUT/f'room-{key}.png',optimize=True)
    return [left,top,right-left,bottom-top]


def build():
    terrain, outside = geometry()
    parts = atlas(SOURCE/'components.png',COMPONENTS,4,3)
    parts.update(atlas(OLD_ART/'surfaces.png',SURFACES,2,3))
    parts['girder'] = Image.open(OUT/'girder.png')
    cable = cable_run(parts['harness-bend'])
    chassis = sized(Image.open(SOURCE/'wall.png').convert('RGBA'),(520,300),.66)
    sheet = Image.open(SOURCE/'materials.png').convert('RGBA')
    rears = [sized(sheet.crop((i%2*sheet.width//2, i//2*sheet.height//2,
                              (i%2+1)*sheet.width//2,(i//2+1)*sheet.height//2)),(632,356),.70)
             for i in range(4)]
    rooms, objects = [], []
    props = {}
    def register(key):
        file = OUT/(key+'.png')
        props[key] = {'image':'fracture/'+file.name,'sha256':hashlib.sha256(file.read_bytes()).hexdigest(),'art_source':'host_image'}
    for k in ('rotor','shutter','braid','earth-bond','clamp','socket','test-pins','spindle','filter-cap'):
        register(k)
    for key,(label,parts_of_room) in ROOMS.items():
        rect = xywh(bounds(parts_of_room))
        boundary_count = len(terrain[key])-len(LEDGES.get(key, ()))
        rooms.append({'id':key,'name':label,'rect':rect,'footprint':[xywh(r) for r in parts_of_room],
                      'rim':terrain[key][:boundary_count]})
        rear = (0 if key in ('intake','rift','kiln','load-test-chamber','earth') else
                2 if key in ('spindle','crown','ring','core') else
                3 if key in ('needle','pocket','output-terminal') else 1)
        rooms[-1]['case_rect'] = bake_room(key,terrain[key],parts,rears[rear],chassis,cable)
        register('case-'+key)
        prop = 'room-'+key
        register(prop)
        objects.append({'id':prop,'prop':prop,'x':rect[0],'y':rect[1],'scale':2,'anchor_px':[0,0],
                        'sort_y':rect[1],'occupant_policy':'static_back'})
    passages, devices = [], []
    for a,b,axis,pos,lo,hi,kind in PORTS:
        x,y = (pos,(lo+hi)//2) if axis=='v' else ((lo+hi)//2,pos)
        passages.append([a,b,kind,x,y,axis])
        if kind in ('shutter','boss-shutter','hatch'):
            devices.append({'kind':kind,'rect':[x-16,lo,32,hi-lo]})
    stations = [dict(id=k,kind=kind,x=x,y=y-41.5,reach=76,**({'to':to[0]} if to else {}))
                for k,kind,x,y,*to in STATIONS]
    anchors = {}
    for key,pads in CHARGE_PADS.items():
        for i,(cx,cy) in enumerate(pads):
            anchors[f'{key}-{i+1}']={'point':[cx,cy],'variants':[[cx-6,cy],[cx+6,cy]]}
    data={'schema':'generate2dmap.map_bundle.v2','id':'atx-case','name':'ATX Power Supply',
          'world':{'width':SIZE[0],'height':SIZE[1],'unit':'px'},
          'camera':{'bounds':[0,0,*SIZE],'rooms':rooms},
          'layers':[{'name':'chassis','kind':'objects','rotor':{'prop':'rotor','rect':[210,820,482,482],
                    'diameter_px':398,'degrees_per_second':72}}],
          'props':props,'objects':objects,'collision':{'actorRadius':24,'ySquash':1,
          'rects':[r for surfaces in terrain.values() for r in surfaces]+outside,
          'power_devices':devices,'busbar':[4950,2784,180,12],'output_lock':xywh(bounds(ROOMS['output-terminal'][1]))},
          'spawns':[{'id':'start','x':460,'y':1310.5,'feet_y':1352,'entry_origin':[460,936]}],
          'enemies':[{'kind':kind,'position':[x,y],'x_limits':[lo,hi]} for kind,x,y,lo,hi in ENEMIES],
          'interactions':stations,'anchors':anchors,'passages':passages}
    (LEVEL/'map.json').write_text(json.dumps(data,indent=2)+'\n',encoding='utf8')
    title = Image.open(OUT/'room-intake.png')
    plate = Image.open(OUT/'case-intake.png')
    plate.alpha_composite(title,(136,112))
    ImageOps.fit(plate.convert('RGB'),(640,360),method=Image.Resampling.BOX).save(LEVEL/'far.png')


if __name__=='__main__':
    build()
