"""Draw the app icons as PNG files: a white tick in a stamp frame on violet.

Phones want PNG icons in fixed sizes, and a "maskable" one that Android can
crop to a circle, squircle or square. Run once after changing the icon:

    pip install pillow
    python web/scripts/make_icons.py
"""
from pathlib import Path

from PIL import Image, ImageDraw

PUBLIC = Path(__file__).resolve().parent.parent / "public"
VIOLET = "#5a2db8"
WHITE = "#ffffff"
SCALE = 4  # draw big, then shrink, for smooth edges


def motif(big, unit):
    """The stamp frame and tick on a clear layer, `unit` = 1/32 of the picture."""
    layer = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    pen = ImageDraw.Draw(layer)
    c = big / 2
    half = 10.5 * unit
    pen.rounded_rectangle((c - half, c - half, c + half, c + half), radius=3 * unit, outline=WHITE, width=round(1.6 * unit))
    tick = [(c - 5 * unit, c + 0.5 * unit), (c - 1.2 * unit, c + 4.2 * unit), (c + 5.5 * unit, c - 4 * unit)]
    pen.line(tick, fill=WHITE, width=round(2.6 * unit), joint="curve")
    for x, y in (tick[0], tick[-1]):  # round ends
        r = 1.3 * unit
        pen.ellipse((x - r, y - r, x + r, y + r), fill=WHITE)
    return layer.rotate(6, resample=Image.BICUBIC)  # stamps never land straight


def draw(size, maskable):
    big = size * SCALE
    image = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    pen = ImageDraw.Draw(image)
    if maskable:
        # Android may cut away everything outside the middle 80% circle.
        pen.rectangle((0, 0, big, big), fill=VIOLET)
        unit = big * 0.72 / 32
    else:
        pen.rounded_rectangle((0, 0, big - 1, big - 1), radius=big * 0.22, fill=VIOLET)
        unit = big * 0.9 / 32
    image.alpha_composite(motif(big, unit))
    return image.resize((size, size), Image.LANCZOS)


if __name__ == "__main__":
    for size in (192, 512):
        draw(size, maskable=False).save(PUBLIC / f"icon-{size}.png", optimize=True)
    draw(512, maskable=True).save(PUBLIC / "icon-maskable-512.png", optimize=True)
    draw(180, maskable=True).convert("RGB").save(PUBLIC / "apple-touch-icon.png", optimize=True)
    print("Icons written to", PUBLIC)
