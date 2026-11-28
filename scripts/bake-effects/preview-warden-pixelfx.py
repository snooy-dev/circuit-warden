"""Bake the two pixelfx nail studies and play them over the Warden's attack poses."""
from pathlib import Path
import runpy
import subprocess

from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
STUDY = ROOT / "art/warden/nail-sprite-study"
MOTIONS = {"ground": "ground-attack", "air": "air-attack", "down": "downstrike"}
SIZE = (512, 448)


def build(style):
    output = STUDY / "pixelfx" / style
    output.mkdir(parents=True, exist_ok=True)
    poses = [Image.new("RGB", (750, 248), "#152431") for _ in range(7)]
    for col, (motion, clip) in enumerate(MOTIONS.items()):
        white = Image.open(STUDY / f"{motion}.png").getchannel("A")
        boxes = [(i*512, 0, (i+1)*512, 448) for i in range(6)]
        masks = b"".join(white.crop(box).tobytes() for box in boxes)
        pixels = subprocess.run(["node", HERE / "warden-pixelfx.mjs", motion, style],
                                input=masks, capture_output=True, check=True).stdout
        frames = Image.frombytes("RGBA", (512, 6*448), pixels)
        sheet = Image.new("RGBA", white.size)
        body = Image.open(ROOT / f"art/game-ready/warden/combat/{clip}.png").convert("RGBA")
        for i, body_index in enumerate((0, 1, 2, 2, 3, 3, 4)):
            pose = Image.new("RGBA", SIZE, "#152431")
            pose.alpha_composite(body.crop((256*body_index, 0, 256*(body_index+1), 224)), (128, 136))
            if i < 6:
                fx = frames.crop((0, i*448, 512, (i+1)*448))
                sheet.paste(fx, boxes[i][:2])
                pose.alpha_composite(fx)
            poses[i].paste(pose.crop((155, 145, 405, 393)), (250*col, 0))
        sheet.save(output / f"{motion}.png")
    poses[2].save(output / "peak.png")
    poses[0].save(output / "poses.gif", save_all=True, append_images=poses[1:],
                  duration=[85, 65, 60, 60, 55, 55, 390], loop=0)


if __name__ == "__main__":
    if not all((STUDY / f"{motion}.png").exists() for motion in MOTIONS):
        runpy.run_path(str(HERE / "warden-sprite-study.py"), run_name="__main__")
    for variant in ("edge", "bridge"):
        build(variant)
