"""Read installed Hollow Knight clips and atlas; reconstruct registered transparent frames."""
import argparse
import json
from pathlib import Path
import UnityPy
from UnityPy.helpers.TypeTreeGenerator import TypeTreeGenerator
from PIL import Image, ImageChops, ImageOps

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'art/warden/electric-energy-slash/game-source'


def extract(game):
    env=UnityPy.load(str(game/'hollow_knight_Data/resources.assets'))
    version=next(iter(env.files.values())).unity_version
    generator=TypeTreeGenerator(version)
    generator.load_local_game(str(game))
    env.typetree_generator=generator
    objects={o.path_id:o for o in env.objects}
    def mono(ident):
        o=objects[ident]
        return o.read_typetree(nodes=o.generate_monobehaviour_node())
    clips=mono(20600)['clips']
    collection=mono(20598)
    atlas=objects[376].read().image.convert('RGBA')
    OUT.mkdir(parents=True,exist_ok=True)
    audit={'source':str(game/'hollow_knight_Data/resources.assets'),'unityVersion':version,'clips':{},'differences':[]}
    for name in ['SlashEffect','SlashEffectAlt','DownSlashEffect']:
        clip=next(c for c in clips if c['name']==name)
        assert clip['fps']==40 and len(clip['frames'])==6
        frames=[]
        for index,f in enumerate(clip['frames']):
            d=collection['spriteDefinitions'][f['spriteId']]
            bounds=d['untrimmedBoundsData'];pos=d['positions'];uv=d['uvs']
            canvas=Image.new('RGBA',(round(bounds[1]['x']*64),round(bounds[1]['y']*64)))
            # The two transparent sentinel frames use a 1px mesh and UVs outside the atlas.
            if all(0<=v['x']<=1 and 0<=v['y']<=1 for v in uv):
                w,h=atlas.size
                box=(round(min(v['x'] for v in uv)*w),round((1-max(v['y'] for v in uv))*h),
                     round(max(v['x'] for v in uv)*w),round((1-min(v['y'] for v in uv))*h))
                tile=atlas.crop(box)
                left=round((min(v['x'] for v in pos)-bounds[0]['x']+bounds[1]['x']/2)*64)
                top=round((bounds[0]['y']+bounds[1]['y']/2-max(v['y'] for v in pos))*64)
                canvas.paste(tile,(left,top))
            # Only alpha defines the neutral white slash. Hidden atlas RGB is not visible artwork.
            neutral=Image.new('RGBA',canvas.size,'white');neutral.putalpha(canvas.getchannel('A'))
            neutral.save(OUT/f'{name}_{index:03}.png');frames.append(neutral)
            old=ROOT/f'art/warden/nail-sprite-study/source/{name}_{index:03}.png'
            if old.exists():
                previous=Image.open(old).getchannel('A');current=neutral.getchannel('A')
                error=sum(ImageChops.difference(previous,current).get_flattened_data())/(current.width*current.height)
                audit['differences'].append(dict(clip=name,frame=index,alphaMeanError=error,
                    previousBounds16=previous.point(lambda a:255 if a>=16 else 0).getbbox(),
                    gameBounds16=current.point(lambda a:255 if a>=16 else 0).getbbox()))
        audit['clips'][name]={'fps':clip['fps'],'spriteIds':[f['spriteId'] for f in clip['frames']]}
        for motion,scale,offset in ([('ground',.85,(124,129)),('air',.85,(131,126))] if name=='SlashEffect' else
                                    [('down',.75,(188,224))] if name=='DownSlashEffect' else [('alternate',.85,(124,129))]):
            sheet=Image.new('RGBA',(3072,448))
            for i,frame in enumerate(frames):
                image=ImageOps.mirror(frame).resize(tuple(round(v*scale) for v in frame.size),Image.Resampling.LANCZOS)
                sheet.paste(image,(i*512+offset[0],offset[1]))
            sheet.save(OUT/f'{motion}.png')
    (OUT/'audit.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('Extracted and registered 18 game frames at 40fps')


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--game',type=Path,default=Path('G:/SteamLibrary/steamapps/common/Hollow Knight'))
    extract(parser.parse_args().game)
