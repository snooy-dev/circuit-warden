"""Bake the pixelfx current filaments and play them over the Warden's attack poses."""
from pathlib import Path
import argparse
import runpy
import subprocess

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
STUDY = ROOT / "art/warden/nail-sprite-study"
MOTIONS = {"ground": "ground-attack", "air": "air-attack", "down": "downstrike"}
SIZE = (512, 448)


def build(style):
    output = STUDY / "pixelfx" / style
    output.mkdir(parents=True, exist_ok=True)
    body_indices = (0,1,2,2,2,2,3,3,3,3,4) if style in ("surge", "surge-arcs") else (0,1,2,2,3,3,4)
    count = len(body_indices)-1
    renderer = "warden-edge-bridge.mjs" if style in ("edge-plus", "bridge-plus", "surface") else "warden-pixelfx.mjs"
    poses = [Image.new("RGB", (750, 248), "#152431") for _ in body_indices]
    if style == "hibit":
        electrify = runpy.run_path(str(HERE / "warden-sprite-study.py"))["electrify"]
    for col, (motion, clip) in enumerate(MOTIONS.items()):
        white = Image.open(STUDY / f"{motion}.png").getchannel("A")
        boxes = [(i*512, 0, (i+1)*512, 448) for i in range(6)]
        if style == "hibit":
            source = Image.open(STUDY / f"{motion}.png")
            frames = Image.new("RGBA", (512, count*448))
            for i, box in enumerate(boxes):
                arc = electrify(source.crop(box), motion, i, core_width=3)
                logical = arc.resize((256, 224), Image.Resampling.BOX)
                frames.paste(logical.resize(SIZE, Image.Resampling.NEAREST), (0, i*448))
        else:
            masks = b"".join(white.crop(box).tobytes() for box in boxes)
            pixels = subprocess.run(["node", HERE / renderer, motion, style],
                                    input=masks, capture_output=True, check=True).stdout
            frames = Image.frombytes("RGBA", (512, count*448), pixels)
        sheet = Image.new("RGBA", (512*count,448))
        body = Image.open(ROOT / f"art/game-ready/warden/combat/{clip}.png").convert("RGBA")
        for i, body_index in enumerate(body_indices):
            pose = Image.new("RGBA", SIZE, "#152431")
            pose.alpha_composite(body.crop((256*body_index, 0, 256*(body_index+1), 224)), (128, 136))
            if i < count:
                fx = frames.crop((0, i*448, 512, (i+1)*448))
                sheet.paste(fx, (512*i,0))
                pose.alpha_composite(fx)
            poses[i].paste(pose.crop((155, 145, 405, 393)), (250*col, 0))
        sheet.save(output / f"{motion}.png")
    poses[2].save(output / "peak.png")
    poses[0].save(output / "poses.gif", save_all=True, append_images=poses[1:],
                  duration=([85,65,30,30,30,30,30,25,30,25,390] if style in ("surge", "surge-arcs") else [85,65,60,60,55,55,390]), loop=0)


def compare_styles():
    variants = [("core", "단일 맥동"), ("braid", "교차 전류"), ("pulse", "연속 펄스"),
                ("fork", "분기 방전"), ("corona", "코로나 방전")]
    panels = [Image.new("RGB", (682, 900), "#152431") for _ in range(7)]
    font = ImageFont.truetype("C:/Windows/Fonts/malgun.ttf", 17)
    for row, (style, label) in enumerate(variants):
        build(style)
        with Image.open(STUDY / "pixelfx" / style / "poses.gif") as clip:
            for i, panel in enumerate(panels):
                clip.seek(i)
                frame = clip.convert("RGB")
                frame.thumbnail((540, 179), Image.Resampling.LANCZOS)
                panel.paste(frame, (136, row*180))
                draw = ImageDraw.Draw(panel)
                draw.text((10, row*180+65), f"{row+1}. {label}", font=font, fill="#e4f8ff")
                draw.line((0,row*180+179,681,row*180+179), fill="#30404a")
    out = STUDY / "pixelfx"
    panels[2].save(out / "five-styles.png")
    panels[0].save(out / "five-styles.gif", save_all=True, append_images=panels[1:],
                   duration=[85,65,60,60,55,55,390],loop=0)


if __name__ == "__main__":
    if not all((STUDY / f"{motion}.png").exists() for motion in MOTIONS):
        runpy.run_path(str(HERE / "warden-sprite-study.py"), run_name="__main__")
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--styles", action="store_true")
    group.add_argument("--surge", action="store_true")
    group.add_argument("--split-core", action="store_true")
    group.add_argument("--surge-arcs", action="store_true")
    group.add_argument("--edge-bridge", action="store_true")
    group.add_argument("--surface", action="store_true")
    group.add_argument("--hibit", action="store_true")
    args = parser.parse_args()
    if args.hibit:
        build("hibit")
    elif args.surface:
        build("surface")
    elif args.edge_bridge:
        build("edge-plus")
        build("bridge-plus")
    elif args.surge_arcs:
        build("surge-arcs")
    elif args.surge:
        build("surge")
    elif args.styles:
        compare_styles()
    elif args.split_core:
        build("split-core")
    else:
        build("filaments")
