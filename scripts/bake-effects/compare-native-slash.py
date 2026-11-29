"""원본과 신규 검광을 이동·확대 없이 겹쳐 검사한다. 방전은 제외한다."""
from pathlib import Path
import json
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT=Path(__file__).resolve().parents[2]
BASE=ROOT/'art/warden/electric-energy-slash'
OUT=BASE/'native-v4'


def build():
    font=ImageFont.truetype('C:/Windows/Fonts/malgun.ttf',15)
    board=Image.new('RGB',(1280,960),'#101c2c');metrics={}
    for row,m in enumerate(['ground','air','down']):
        old=Image.open(BASE/'game-source'/f'{m}.png').convert('RGBA')
        new=Image.open(OUT/f'{m}-body.png').convert('RGBA');metrics[m]=[]
        for col,f in enumerate(range(2,6)):
            box=(f*512,0,(f+1)*512,448)
            a=np.asarray(old.crop(box))[:,:,3]>32;b=np.asarray(new.crop(box))[:,:,3]>32
            rgb=np.zeros((448,512,3),dtype=np.uint8);rgb[:]=[16,28,44]
            rgb[a&~b]=[0,205,255];rgb[b&~a]=[255,120,45];rgb[a&b]=[240,245,255]
            im=Image.fromarray(rgb).crop((134,120,454,408))
            board.paste(im,(col*320,row*320+30))
            iou=float((a&b).sum()/max(1,(a|b).sum()))
            metrics[m].append(dict(frame=f,iou=round(iou,4),referenceBounds=old.crop(box).getchannel('A').point(lambda p:255 if p>32 else 0).getbbox(),candidateBounds=new.crop(box).getchannel('A').point(lambda p:255 if p>32 else 0).getbbox()))
            ImageDraw.Draw(board).text((col*320+7,row*320+5),f'{m} {f*25}ms · 겹침 {iou:.0%}',font=font,fill='white')
    board.save(OUT/'overlay.png')
    (OUT/'overlay.json').write_text(json.dumps(metrics,indent=2),encoding='utf-8')
    print(json.dumps(metrics))


if __name__=='__main__':build()
