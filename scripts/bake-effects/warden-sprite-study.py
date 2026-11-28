"""Build the white nail study from numbered, transparent sprite frames."""
from pathlib import Path
from urllib.request import urlopen

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageOps


ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT / "art/warden/nail-sprite-study"
REVISION = "7761cb3cb24e2804f32556224f1c0a108bde4503"
SOURCE = f"https://raw.githubusercontent.com/AHY8507/Hollow-Knight/{REVISION}/assets/game/effects"
CELL = (512, 448)

# Each fork shares a junction with its trunk. Coordinates are local to the alpha box.
# The second exposure breaks down along a different path through the same blade.
DISCHARGES = {
    "side": [
        ([(35,14),(91,28),(77,24),(118,42),(104,43),(119,51),(85,69),(94,58),(56,77)],
         [(104,43),(94,36),(90,38),(68,27)]),
        ([(54,18),(100,31),(89,32),(120,45),(108,49),(117,52),(78,71),(84,63),(49,79)],
         [(108,49),(99,52),(101,48),(85,44)]),
        ([(21,42),(62,31),(52,36),(90,24)], [(62,31),(71,30),(76,26)]),
        ([(45,36),(65,30),(59,34),(83,26)], []),
    ],
    "down": [
        ([(16,42),(21,98),(26,88),(38,120),(42,107),(59,133),(72,120),(68,129),(105,90)],
         [(59,133),(49,127),(46,130),(30,115)]),
        ([(16,55),(22,90),(26,84),(35,110),(39,104),(53,130),(72,117),(68,126),(104,98)],
         [(53,130),(52,120),(48,121),(41,103)]),
        ([(24,18),(18,53),(23,46),(19,73),(27,86)], [(19,73),(23,67),(26,72)]),
        ([(21,33),(18,56),(23,51),(21,70)], []),
    ],
}


def electrify(frame, motion, index, core_width=5):
    alpha = frame.getchannel("A")
    box = alpha.getbbox()
    if box is None:
        return frame.copy()
    mask = alpha.crop(box)
    tail = index >= 4
    depth = ImageChops.multiply(mask.filter(ImageFilter.MinFilter(7)),
                                ImageOps.grayscale(frame.crop(box)))
    color = ImageOps.colorize(depth, "#12396a", "#105aa7" if tail else "#168fbe",
                              mid="#216ccc", midpoint=148)
    trunk, branch = DISCHARGES["down" if motion == "down" else "side"][index - 2]
    # A tapered white arc is both the light source and the brightest shape in the blade.
    arc = Image.new("L", mask.size)
    pen = ImageDraw.Draw(arc)
    for path, width in [(trunk, 2 if tail else core_width), (branch, 2)]:
        for j, (a, b) in enumerate(zip(path, path[1:])):
            pen.line((a, b), fill=255, width=1 if j in (0, len(path)-2) else width)
    glow = arc.filter(ImageFilter.GaussianBlur(3))
    color.paste("#56f6ff", mask=glow)
    color.paste("#83ffff" if index == 5 else "#edffff", mask=arc)
    opacity = (1, 1, .82, .48)[index - 2]
    color.putalpha(mask.point(lambda a: round(a * opacity)))
    result = Image.new("RGBA", CELL)
    result.paste(color, box[:2])
    return result


def original(clip, index):
    name = f"{clip}_{index:03}.png"
    path = OUTPUT / "source" / name
    if not path.exists():
        with urlopen(f"{SOURCE}/{clip}/{name}", timeout=30) as response:
            data = response.read()
        path.write_bytes(data)
    with Image.open(path) as image:
        return image.convert("RGBA")


def build():
    (OUTPUT / "source").mkdir(parents=True, exist_ok=True)
    # Keep one transform across each clip, including its transparent padding.
    # Offsets align each peak with the existing Warden pose in a 512x448 cell.
    motions = [
        ("ground", "SlashEffect", .85, (124, 129)),
        ("air", "SlashEffect", .85, (131, 126)),
        ("down", "DownSlashEffect", .75, (188, 224)),
    ]
    review = Image.new("RGB", (872, 516), "#192430")
    electric_dir = OUTPUT / "discharge"
    electric_dir.mkdir(exist_ok=True)
    labels = ImageDraw.Draw(review)
    for index in range(6):
        labels.text((108 + index * 127, 4), f"{index:03}", fill="white")
    for row, (motion, clip, scale, offset) in enumerate(motions):
        sheet = Image.new("RGBA", (CELL[0] * 6, CELL[1]))
        electric = Image.new("RGBA", sheet.size)
        for index in range(6):
            raw = original(clip, index)
            facing = ImageOps.mirror(raw)
            neutral = ImageOps.grayscale(facing).convert("RGBA")
            neutral.putalpha(facing.getchannel("A"))
            neutral = neutral.resize(tuple(round(n * scale) for n in raw.size),
                                     Image.Resampling.LANCZOS)
            sheet.paste(neutral, (index * CELL[0] + offset[0], offset[1]))
            cell = Image.new("RGBA", CELL)
            cell.paste(neutral, offset)
            electric.paste(electrify(cell, motion, index), (index * CELL[0], 0))
            # Show both at the same facing and framing. Ground and air share source art.
            if motion == "air":
                continue
            top = 24 if row == 0 else 270
            for dy, image, title in [(0, facing, clip), (116, neutral, "Warden")]:
                frame = image.copy()
                # Crop the whole sequence with a fixed window, never each mark separately.
                box = (138, 46, 308, 182) if motion == "ground" else (0, 0, 182, 209)
                ratio = 1 if dy == 0 else scale
                frame = frame.crop(tuple(round(n * ratio) for n in box))
                frame.thumbnail((119, 108), Image.Resampling.LANCZOS)
                x = 104 + index * 127
                review.paste(frame, (x, top + dy), frame)
                if index == 0:
                    labels.text((5, top + dy + 42), title, fill="white")
        sheet.save(OUTPUT / f"{motion}.png")
        electric.save(electric_dir / f"{motion}.png")
    review.save(OUTPUT / "comparison.png")


if __name__ == "__main__":
    build()
