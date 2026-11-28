"""Bake the pixelfx electric-sword study and preview it with the Warden's attack poses."""
import io
import json
import subprocess
from bisect import bisect_right
from itertools import accumulate
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
STUDY = ROOT / "art/warden/nail-sprite-study"
OUTPUT = STUDY / "edge-flash"
ACTOR = ROOT / "art/game-ready/warden"
PAINTER = Path(__file__).with_name("warden-blade-current.mjs")


def bake(motion, clip, settings, runtime_ms):
    white = Image.open(STUDY / f"{motion}.png").convert("RGBA")
    actor = Image.open(ACTOR / clip["sheet"]).convert("RGBA")
    width, height = 512, 448
    sheet = Image.new("RGBA", (7 * width, height))
    poses = []
    for i, pose in enumerate((0, 1, 2, 2, 3, 3, 4)):
        effect = Image.new("RGBA", (width, height))
        if 2 <= i <= 5:
            alpha = white.crop((i * width, 0, (i+1) * width, height)).getchannel("A")
            box = alpha.getbbox()
            mask = alpha.crop(box)
            args = ["node", str(PAINTER), motion, str(i), str(mask.width), str(mask.height)]
            png = subprocess.run(args, input=mask.tobytes(), stdout=subprocess.PIPE, check=True)
            effect.paste(Image.open(io.BytesIO(png.stdout)), box[:2])
        sheet.paste(effect, (i * width, 0))
        frame = Image.new("RGBA", (width, height), "#152332")
        aw, ah = settings["frameSize"]
        frame.alpha_composite(actor.crop((aw*pose, 0, aw*(pose+1), ah)),
                              (256-settings["pivot"][0], 272-settings["pivot"][1]))
        frame.alpha_composite(effect)
        poses.append(frame.crop((155,145,405,393)).convert("RGB"))
    sheet.save(OUTPUT / f"{motion}.png")
    # Split the two sustained attack poses so the current travels during each hold.
    a, b, c, d, e = clip["durationsMs"]
    source_times = [a, b, c/2, c/2, d/2, d/2, e]
    edges = [0] + [round(ms * runtime_ms / sum(source_times)) for ms in accumulate(source_times)]
    durations = [end - start for start, end in zip(edges, edges[1:])]
    # GIF holds are centiseconds. Round boundaries so rounding never shortens the swing.
    gif_edges = [round(ms / 10) * 10 for ms in edges]
    holds = [end - start for start, end in zip(gif_edges, gif_edges[1:])]
    holds[-1] += 450
    poses[0].save(OUTPUT / f"{motion}.gif", save_all=True, append_images=poses[1:],
                  duration=holds, loop=0)
    return poses, durations


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    settings = json.loads((ACTOR / "animations.json").read_text(encoding="utf-8"))
    # Durations after character.load_clips retimes the body animations.
    motions = [("ground", "ground-attack", 340), ("air", "air-attack", 300),
               ("down", "downstrike", 210)]
    preview = Image.new("RGB", (750, 3*248))
    timings = {}
    tracks = []
    for column, (motion, clip, runtime_ms) in enumerate(motions):
        poses, timings[motion] = bake(motion, settings["clips"][clip], settings, runtime_ms)
        tracks.append((poses, list(accumulate(timings[motion]))))
        for row, phase in enumerate((2,3,4)):
            preview.paste(poses[phase], (250*column, 248*row))
    preview.save(OUTPUT / "poses.png")
    # Play all three on the same clock; each shorter motion settles independently.
    strips = []
    for ms in range(10, max(ends[-1] for _, ends in tracks), 20):
        strip = Image.new("RGB", (750,248))
        for column, (poses, ends) in enumerate(tracks):
            strip.paste(poses[min(bisect_right(ends, ms), len(poses)-1)], (250*column, 0))
        strips.append(strip)
    strips[0].save(OUTPUT / "attacks.gif", save_all=True, append_images=strips[1:],
                   duration=[20] * (len(strips)-1) + [470], loop=0)
    (OUTPUT / "timing.json").write_text(json.dumps(timings, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
