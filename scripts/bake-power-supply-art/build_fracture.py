"""단층 기판 전원 구역의 방·개구부·이동면과 새 원화를 게임 데이터로 굽는다."""
import hashlib
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance

ROOT = Path(__file__).resolve().parents[2]
LEVEL = ROOT / 'assets/levels/power-supply'
SOURCE = ROOT / 'art/levels/power-supply/fracture-source'
OUT = LEVEL / 'fracture'
W, H, BASE = 1280, 720, 632
# 이름, 월드에서 차지하는 열·행, 높이(층), 환경 원화, 표시 이름
ROOMS = (
    ('output-terminal',0,0,1,'output','DC OUTPUT SOCKETS'), ('load-test-chamber',1,0,1,'heatsink','RECTIFIER HEATSINK'),
    ('breaker',2,0,1,'filter-bank','OUTPUT FILTER'), ('crown',3,0,1,'transformer','TRANSFORMER SECONDARY'),
    ('porcelain',4,0,1,'isolation','FEEDBACK DAUGHTERBOARD'),
    ('intake',0,1,1,'inlet','FAN INTAKE'), ('rift',1,1,2,'inlet','CHASSIS AIR DUCT'),
    ('gauge',2,1,1,'emi','EMI FILTER'), ('core',3,1,2,'transformer','MAIN TRANSFORMER'),
    ('balcony',4,1,1,'filter-bank','SECONDARY FILTER'), ('needle',5,1,1,'harness','HARNESS GUIDE'),
    ('archive',0,2,1,'isolation','ISOLATION SLOT'), ('ring',2,2,1,'pfc','PFC CHOKE'),
    ('kiln',4,2,1,'heatsink','SWITCHING HEATSINK'), ('pocket',5,2,1,'harness','CABLE RETAINER'),
    ('spindle',0,3,1,'pfc','AUXILIARY WINDING'), ('catch',1,3,1,'bulk','INPUT CAPACITOR'),
    ('braid',2,3,1,'solder','SOLDER SIDE'), ('sump',3,3,1,'solder','DC BUSBAR'),
    ('earth',4,3,1,'earth','CHASSIS EARTH'),
)
# 같은 행의 경계에 직접 뚫리는 통로. 셔터 종류는 해당 경계에서만 적용한다.
SIDE = (
    ('output-terminal','load-test-chamber',0,'boss-shutter'),
    ('load-test-chamber','breaker',0,'shutter'), ('breaker','crown',0,''), ('crown','porcelain',0,''),
    ('intake','rift',1,''), ('rift','gauge',1,''), ('gauge','core',1,''),
    ('core','balcony',1,''), ('balcony','needle',1,''),
    ('archive','rift',2,''), ('rift','ring',2,''), ('ring','core',2,''),
    ('core','kiln',2,''), ('kiln','pocket',2,'hatch'),
    ('spindle','catch',3,''), ('catch','braid',3,''), ('braid','sump',3,''), ('sump','earth',3,''),
)
# 윗방, 아랫방, 구멍의 중심, 통로의 용도. drop은 아래쪽에서 오를 발판이 없다.
SHAFT = (
    ('gauge','ring',704,'drop'), ('crown','core',924,'drop'),
    ('archive','spindle',826,'climb'), ('rift','catch',650,'drop'),
    ('ring','braid',352,'climb'), ('core','sump',790,'drop'),
    ('kiln','earth',420,'climb'), ('needle','pocket',860,'drop'),
    ('balcony','kiln',912,'climb'), ('porcelain','balcony',330,'induction-jump'),
)
# 방 안에서 발로 밟는 고유 지형. 좌상단 원점, 방 내부 좌표.
LEDGES = {
    'intake': [(584,508,260,26),(930,456,166,32)],
    'gauge': [(218,518,220,24),(496,418,256,28),(814,510,244,22)],
    'archive': [(180,520,194,30),(426,428,198,26)],
    'catch': [(196,504,190,26),(446,418,142,24),(754,496,210,22)],
    'braid': [(828,522,208,22),(1072,432,178,28)],
    'ring': [(674,518,284,28),(1000,410,216,26)],
    'spindle': [(126,514,258,30),(446,422,190,26)],
    'sump': [(202,510,190,30),(460,424,198,26),(734,514,194,26)],
    'crown': [(178,510,230,24),(464,416,300,30),(842,510,208,26)],
    'porcelain': [(288,516,160,24),(498,408,176,22),(734,304,238,28)],
    'needle': [(254,522,204,26),(520,410,206,26)],
    'breaker': [(896,510,206,28)],
    'pocket': [(250,510,210,30),(520,418,278,28)],
}
VISTAS = {
    'primary': ('inlet', 'emi', 'transformer', 'bulk', 'pfc', 'isolation'),
    'secondary': ('output', 'heatsink', 'filter-bank', 'solder', 'earth', 'harness'),
}
PARTS=('board','wedge','girder','braid','housing','rotor','contact','spindle','knife','shutter','socket','wire')
STATIONS = ('filter-cap', 'earth-bond', 'clamp', 'test-pins')
SURFACES = ('card-edge', 'extrusion', 'case-lip', 'cable-guide', 'bus-strip', 'bobbin')
MATERIAL = {
    'intake': 'case-lip', 'rift': 'case-lip', 'earth': 'case-lip',
    'load-test-chamber': 'extrusion', 'kiln': 'extrusion',
    'ring': 'bobbin', 'spindle': 'bobbin', 'core': 'bobbin', 'crown': 'bobbin',
    'needle': 'cable-guide', 'pocket': 'cable-guide', 'output-terminal': 'cable-guide',
    'sump': 'bus-strip', 'braid': 'bus-strip',
}
ROOM={r[0]:r for r in ROOMS}


def point(room,x,y):
    _,c,r,*_=ROOM[room]
    return [c*W+x,r*H+y]


def spans(end, gaps):
    start=0
    for a,b in sorted(gaps):
        if a>start:
            yield start,a
        start=max(b,start)
    if start<end:
        yield start,end


def geometry():
    terrain=[]
    devices=[]
    def ledge(room,x,y,w,h):
        terrain.append([*point(room,x,y),w,h])
    for name,col,row,depth,_,_ in ROOMS:
        lower=depth*H-88
        holes=[(x-150,x+150) for a,b,x,mode in SHAFT if a==name]
        for a,b in spans(W,holes):
            ledge(name,a,lower,b-a,88)
        # 상층 바닥과 접하는 천장은 그 바닥 하나로 닫는다.
        if not any(c==col and r+h==row for _,c,r,h,_,_ in ROOMS):
            ledge(name,0,0,W,32)
        for side in (0,1):
            xpos=W-16 if side else 0
            paths=[((rr-row)*H+BASE-210,(rr-row)*H+BASE) for a,b,rr,kind in SIDE
                   if (a if side else b)==name]
            for a,b in spans(depth*H,paths):
                ledge(name,xpos,a,16,b-a)
        if depth==2:
            # 중간 발코니를 양쪽 벽에 두고, 아래에서 지그재그로 올라온다.
            ledge(name,0,BASE,348,40)
            ledge(name,896,BASE,384,40)
            if name=='rift':
                climb=[(445,1228,212),(678,1110,178),(464,992,176),(250,874,198),
                       (470,756,202),(688,640,158),(418,520,218)]
            else:
                climb=[(176,1232,238),(454,1116,180),(680,1000,182),(904,882,202),
                       (692,760,180),(480,640,188),(272,528,174)]
            for x,y,w in climb:ledge(name,x,y,w,24)
        for rect in LEDGES.get(name,()):ledge(name,*rect)
    for a,b,row,kind in SIDE:
        if kind:
            boundary=ROOM[b][1]*W
            devices.append({'kind':kind,'rect':[boundary-16,row*H+BASE-210,32,210]})
    for high,low,x,mode in SHAFT:
        if mode=='drop':continue
        # 마지막 발판은 천장 개구부 안에 놓는다. 양쪽 가장자리까지 한 번의 점프로 닿는다.
        for step in range(1,5 if mode=='induction-jump' else 6):
            offset=-176 if step%2 else 36
            ledge(low,x+offset,BASE-step*120,174,22)
    occupied = {(col, y) for _, col, row, depth, _, _ in ROOMS for y in range(row, row + depth)}
    for row in range(4):
        for col in range(6):
            if (col, row) not in occupied:
                terrain.append([col*W, row*H, W, H])
    return terrain,devices


def reduce_image(im,size,gain=1.0):
    im=im.convert('RGBA').resize(size,Image.Resampling.BOX)
    alpha=im.getchannel('A').point(lambda a:255 if a>=140 else 0)
    rgb=ImageEnhance.Brightness(im.convert('RGB')).enhance(gain)
    out=rgb.quantize(colors=52,dither=Image.Dither.NONE).convert('RGBA')
    out.putalpha(alpha)
    return out


def extract():
    parts={}
    for filename, names, cols, rows in (('hardware', PARTS, 4, 3), ('stations', STATIONS, 2, 2),
                                        ('surfaces', SURFACES, 2, 3)):
        atlas = Image.open(SOURCE / (filename + '.png')).convert('RGBA')
        for i, name in enumerate(names):
            col, row = i % cols, i // cols
            cell = atlas.crop((col*atlas.width//cols, row*atlas.height//rows,
                               (col+1)*atlas.width//cols, (row+1)*atlas.height//rows))
            if filename == 'surfaces':
                cell = cell.crop((cell.width//60, cell.height//5,
                                  cell.width-cell.width//60, cell.height-cell.height//5))
            bounds = cell.getchannel('A').point(lambda a: 255 if a >= 160 else 0).getbbox()
            parts[name] = cell.crop(bounds)
    return parts


def art(data):
    OUT.mkdir(exist_ok=True)
    raw=extract()
    for sheet, names in VISTAS.items():
        atlas = Image.open(SOURCE / (sheet + '.png')).convert('RGB')
        for i, name in enumerate(names):
            col, row = i % 3, i // 3
            cell = atlas.crop((col*atlas.width//3+2, row*atlas.height//2+2,
                              (col+1)*atlas.width//3-2, (row+1)*atlas.height//2-2))
            im = reduce_image(cell, (640,360), .66).convert('RGB')
            im.save(OUT / (name + '.png'), optimize=True)
            if name == 'inlet':
                im.save(LEVEL / 'far.png', optimize=True)
    for name in (*PARTS, *STATIONS):
        src=raw[name]
        im=reduce_image(src,(max(1,round(src.width*.45)),max(1,round(src.height*.45))))
        im.save(OUT/f'{name}.png',optimize=True)
    for name,col,row,depth,_,_ in ROOMS:
        left,top=col*W,row*H
        layer=Image.new('RGBA',(W//2,depth*H//2))
        draw=ImageDraw.Draw(layer)
        for x,y,w,h in data['collision']['rects']:
            if not(left<=x<left+W and top<=y<top+depth*H):continue
            lx,ly=(x-left)//2,(y-top)//2
            if h>w:
                piece=reduce_image(raw['girder'],(max(1,w//2),85),.82)
                for yy in range(0,h//2,85):
                    layer.alpha_composite(piece.crop((0,0,piece.width,min(85,h//2-yy))),(lx,ly+yy))
            else:
                # 실제 상단은 폭 전체에 이어진 구리 박판. 아래는 층상 기판이나 부러진 절연체다.
                draw.rectangle((lx,ly,lx+w//2-1,ly+max(1,h//2)-1),fill='#223035')
                material = MATERIAL.get(name, 'card-edge')
                block=reduce_image(raw[material], (min(245,max(1,w//2)),max(3,min(30,h//2))),1.04)
                for xx in range(0,w//2,block.width):
                    piece=block.crop((0,0,min(block.width,w//2-xx),block.height))
                    layer.alpha_composite(piece,(lx+xx,ly))
                highlight = '#9eaa9a' if material != 'bus-strip' else '#c49261'
                draw.line((lx,ly,lx+w//2-1,ly),fill=highlight)
                if 20<=h<=40 and w>=100 and material in ('card-edge', 'case-lip', 'extrusion'):
                    support=reduce_image(raw['wedge'],(min(w//4,48),min(w//8,26)),.72)
                    layer.alpha_composite(support,(lx+5,ly+h//2-1))
        if name=='intake':
            mount=reduce_image(raw['housing'],(188,188),.85)
            layer.alpha_composite(mount,(52,116))
            rail=reduce_image(raw['girder'],(13,142),.76)
            for xx in (56,224):
                layer.alpha_composite(rail,(xx,22));layer.alpha_composite(rail,(xx,174))
            layer.alpha_composite(reduce_image(raw['wire'],(24,96)),(189,14))
        layer.save(OUT/f'room-{name}.png',optimize=True)
    clip=json.loads((LEVEL/'power-entry.json').read_text())
    fx=Image.open(SOURCE/'arc.png').convert('RGBA')
    fx=fx.crop(fx.getchannel('A').point(lambda a:255 if a>=150 else 0).getbbox())
    origin=data['spawns'][0]['entry_origin']; feet=data['spawns'][0]['feet_y']
    h=round((feet-origin[1])/clip['scale'])
    bolt=reduce_image(fx,(68,h))
    framew,frameh=clip['frameSize'];px,py=clip['pivot']
    sheet=Image.new('RGBA',(framew*4,frameh*5))
    for i in range(16):
        ex=min(h,round(h*((i+1)/5)**1.55))
        frame=Image.new('RGBA',(framew,frameh))
        frag=bolt.crop((0,0,68,ex))
        if i>5:frag.putalpha(frag.getchannel('A').point(lambda a:round(a*(16-i)/11)))
        frame.alpha_composite(frag,(px-34,py))
        sheet.alpha_composite(frame,(i%4*framew,i//4*frameh))
    sheet.save(LEVEL/'power-entry.png',optimize=True)


def build():
    rects,devices=geometry()
    rooms=[{'id':name,'name':label,'rect':[c*W,r*H,W,h*H],'art':bg}
           for name,c,r,h,bg,label in ROOMS]
    def port(id,kind,room,x,feet=BASE,**more):
        return dict(id=id,kind=kind,x=point(room,x,feet)[0],y=point(room,x,feet)[1]-41.5,reach=76,**more)
    interactions=[
        port('output','output','output-terminal',360),port('relay','relay','earth',958),
        port('hatch-release','latch','pocket',122),port('pickup','inductor','spindle',552,422),
        port('buffer','buffer','porcelain',840,304),
        port('intake-tap','conduit','intake',884,to='roof-tap'),
        port('roof-tap','conduit','breaker',860,to='intake-tap'),
        port('coil-tap','conduit','spindle',220,to='blind-tap'),
        port('blind-tap','conduit','archive',270,520,to='coil-tap'),
        port('upper-tap','conduit','balcony',280,to='crown-tap'),
        port('crown-tap','conduit','crown',550,416,to='upper-tap')]
    enemies=[]
    for kind,room,x,y,lo,hi in (
        ('metal_dust','gauge',1020,BASE,918,1140),('metal_dust','catch',972,BASE,900,1110),
        ('metal_dust','braid',1000,BASE,870,1130),('metal_dust','breaker',488,BASE,376,640),
        ('cooling_fan','rift',720,420,560,720),('cooling_fan','balcony',710,324,540,710),
        ('leaking_capacitor','kiln',192,BASE,192,192),('leaking_capacitor','ring',1000,BASE,1000,1000),
        ('power_assembly','load-test-chamber',680,BASE,290,1020)):
        enemies.append(dict(kind=kind,position=point(room,x,y),x_limits=[point(room,lo,0)[0],point(room,hi,0)[0]]))
    anchors={}
    for name,x,y in [('intake',660,428),('rift',565,876),('rift',952,480),('gauge',620,328),
                     ('ring',820,430),('core',798,862),('core',306,426),('sump',560,330),
                     ('catch',550,320),('spindle',532,322),('archive',480,328),
                     ('earth',762,500),('kiln',690,440),('balcony',840,380),('needle',600,308),
                     ('porcelain',770,220),('crown',660,310),('breaker',988,418),
                     ('braid',910,422),('load-test-chamber',420,454),('load-test-chamber',970,420)]:
        xx,yy=point(name,x,y);anchors[f'pad-{len(anchors)+1}']={'point':[xx,yy],'variants':[[xx-8,yy+4],[xx+8,yy-4]]}
    player=point('intake',402,BASE)
    data={'schema':'generate2dmap.map_bundle.v2','id':'fracture','name':'ATX Power Supply',
          'world':{'width':W*6,'height':H*4,'unit':'px'},'camera':{'bounds':[0,0,W*6,H*4],'rooms':rooms},
          'layers':[{'name':'chassis','kind':'objects','rotor':{'prop':'rotor','rect':[*point('intake',104,232),376,376],'diameter_px':306,'degrees_per_second':72}}],
          'props':{},'objects':[],'collision':{'actorRadius':24,'ySquash':1,'rects':rects,'power_devices':devices,
          'busbar':[*point('sump',568,BASE-12),224,12],'output_lock':rooms[0]['rect']},
          'spawns':[{'id':'start','x':player[0],'y':player[1]-41.5,'feet_y':player[1],'entry_origin':point('intake',402,216)}],
          'enemies':enemies,'interactions':interactions,'anchors':anchors,
          'passages':[[a,b,kind or 'walk',ROOM[b][1]*W,r*H+BASE-105] for a,b,r,kind in SIDE]
                     +[[a,b,m,*point(a,x,ROOM[a][3]*H-44)] for a,b,x,m in SHAFT]}
    art(data)
    for asset in (*VISTAS['primary'], *VISTAS['secondary'], *PARTS, *STATIONS, *('room-'+r[0] for r in ROOMS)):
        f = OUT / (asset + '.png')
        data['props'][f.stem]={'image':f'fracture/{f.name}','sha256':hashlib.sha256(f.read_bytes()).hexdigest(),'art_source':'host_image'}
    for room in rooms:
        x,y,w,h=room['rect'];prop='room-'+room['id']
        data['objects'].append({'id':prop,'prop':prop,'x':x,'y':y,'scale':2,'anchor_px':[0,0],
                                'sort_y':y,'occupant_policy':'static_back'})
    (LEVEL/'map.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf8')

if __name__=='__main__':
    build()
