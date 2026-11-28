"""Build the white nail study from numbered, transparent sprite frames."""
from pathlib import Path
from urllib.request import urlopen

from PIL import Image, ImageDraw, ImageOps


ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT / "art/warden/nail-sprite-study"
REVISION = "7761cb3cb24e2804f32556224f1c0a108bde4503"
SOURCE = f"https://raw.githubusercontent.com/AHY8507/Hollow-Knight/{REVISION}/assets/game/effects"
CELL = (512, 448)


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
    labels = ImageDraw.Draw(review)
    for index in range(6):
        labels.text((108 + index * 127, 4), f"{index:03}", fill="white")
    for row, (motion, clip, scale, offset) in enumerate(motions):
        sheet = Image.new("RGBA", (CELL[0] * 6, CELL[1]))
        for index in range(6):
            raw = original(clip, index)
            facing = ImageOps.mirror(raw)
            neutral = ImageOps.grayscale(facing).convert("RGBA")
            neutral.putalpha(facing.getchannel("A"))
            neutral = neutral.resize(tuple(round(n * scale) for n in raw.size),
                                     Image.Resampling.LANCZOS)
            sheet.paste(neutral, (index * CELL[0] + offset[0], offset[1]))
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
    review.save(OUTPUT / "comparison.png")


if __name__ == "__main__":
    build()
