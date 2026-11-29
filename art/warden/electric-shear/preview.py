from pathlib import Path
import json
from PIL import Image,ImageDraw

root=Path(__file__).resolve().parent
frames=[]
for i in range(8):
    canvas=Image.new('RGB',(768,224),'#101624')
    for col,kind in enumerate(['ground','air','down']):
        data=json.loads((root/f'{kind}.json').read_text())
        f=data['frames'][i]['frame']
        with Image.open(root/f'{kind}.png') as sheet:
            im=sheet.crop((f['x'],f['y'],f['x']+f['w'],f['y']+f['h']))
            canvas.paste(im,(col*256,0),im)
        ImageDraw.Draw(canvas).text((col*256+12,8),kind.upper(),fill='#aecbda')
    frames.append(canvas)
for name,scale in [('preview',1),('slow',3)]:
    frames[0].save(root/f'{name}.gif',save_all=True,append_images=frames[1:],duration=[(20 if i%2==0 else 30)*scale for i in range(7)]+[700],loop=0,disposal=2)
frames[1].save(root/'peak.png')
