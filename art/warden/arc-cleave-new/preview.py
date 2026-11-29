from pathlib import Path
import json
from PIL import Image,ImageDraw
root=Path(__file__).resolve().parent
for draft in ['a','c']:
    frames=[]
    for i in range(7):
        out=Image.new('RGB',(768,224),'#101624')
        for col,kind in enumerate(['ground','air','down']):
            name=f'{draft}-{kind}'
            meta=json.loads((root/f'{name}.json').read_text());r=meta['frames'][i]['frame']
            with Image.open(root/f'{name}.png') as sheet:
                tile=sheet.crop((r['x'],r['y'],r['x']+256,r['y']+224))
                out.paste(tile,(col*256,0),tile)
            ImageDraw.Draw(out).text((col*256+8,8),f'{draft.upper()} / {kind}',fill='#a6ccdf')
        frames.append(out)
    for suffix,speed in [('preview',1),('slow',3)]:
        frames[0].save(root/f'{draft}-{suffix}.png',save_all=True,append_images=frames[1:],duration=[25*speed]*6+[700],loop=0,disposal=0,blend=0)
    frames[1].save(root/f'{draft}-peak.png')
