"""Renders traffic-light PNGs to assets/. Run directly to regenerate."""
import os
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter

COLORS = {
    "red":    {"bright": (255, 80, 80),  "dim": (140, 30, 30),  "off_a": (60, 25, 25),  "off_b": (25, 12, 12)},
    "yellow": {"bright": (255, 215, 70), "dim": (170, 130, 20), "off_a": (60, 55, 25),  "off_b": (25, 22, 12)},
    "green":  {"bright": (90, 230, 90),  "dim": (30, 140, 30),  "off_a": (25, 60, 25),  "off_b": (12, 25, 12)},
}

GLOW_RATIO = 1.6


def _radial_gradient(size, inner_color, outer_color):
    w, h = size, size
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    cx, cy = w / 2, h / 2
    max_r = w / 2
    pixels = img.load()
    for y in range(h):
        for x in range(w):
            dx, dy = x - cx, y - cy
            d = (dx * dx + dy * dy) ** 0.5
            if d > max_r:
                continue
            t = d / max_r
            r = int(inner_color[0] * (1 - t) + outer_color[0] * t)
            g = int(inner_color[1] * (1 - t) + outer_color[1] * t)
            b = int(inner_color[2] * (1 - t) + outer_color[2] * t)
            pixels[x, y] = (r, g, b, 255)
    return img


def render_light(color: str, on: bool, size: int = 36) -> Image.Image:
    canvas_size = int(size * GLOW_RATIO)
    canvas = Image.new("RGBA", (canvas_size, canvas_size), (0, 0, 0, 0))
    cfg = COLORS[color]
    offset = (canvas_size - size) // 2

    # 1. Outer glow (only when on)
    if on:
        glow = Image.new("RGBA", (canvas_size, canvas_size), (0, 0, 0, 0))
        gd = ImageDraw.Draw(glow)
        glow_color = cfg["bright"] + (90,)
        gd.ellipse([4, 4, canvas_size - 4, canvas_size - 4], fill=glow_color)
        glow = glow.filter(ImageFilter.GaussianBlur(radius=size * 0.18))
        canvas = Image.alpha_composite(canvas, glow)

    # 2. Light body (radial gradient)
    if on:
        body = _radial_gradient(size, cfg["bright"], cfg["dim"])
    else:
        body = _radial_gradient(size, cfg["off_a"], cfg["off_b"])

    mask = Image.new("L", (size, size), 0)
    md = ImageDraw.Draw(mask)
    md.ellipse([0, 0, size - 1, size - 1], fill=255)
    body.putalpha(mask)
    canvas.paste(body, (offset, offset), body)

    # 3. Top-left highlight
    highlight = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    hd = ImageDraw.Draw(highlight)
    hl_alpha = 110 if on else 35
    hd.ellipse(
        [size * 0.18, size * 0.12, size * 0.62, size * 0.42],
        fill=(255, 255, 255, hl_alpha),
    )
    highlight = highlight.filter(ImageFilter.GaussianBlur(radius=2))
    canvas.paste(highlight, (offset, offset), highlight)

    # 4. Dark rim
    rim = Image.new("RGBA", (canvas_size, canvas_size), (0, 0, 0, 0))
    rd = ImageDraw.Draw(rim)
    rd.ellipse(
        [offset, offset, offset + size - 1, offset + size - 1],
        outline=(0, 0, 0, 200), width=1,
    )
    canvas = Image.alpha_composite(canvas, rim)

    return canvas


def render_frame(width: int = 64, height: int = 168, radius: int = 12) -> Image.Image:
    img = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    for y in range(height):
        t = y / height
        gray = int(42 * (1 - t) + 28 * t)
        d.line([(0, y), (width, y)], fill=(gray, gray, gray, 255))

    mask = Image.new("L", (width, height), 0)
    md = ImageDraw.Draw(mask)
    md.rounded_rectangle([0, 0, width - 1, height - 1], radius=radius, fill=255)
    img.putalpha(mask)

    border = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    bd = ImageDraw.Draw(border)
    bd.rounded_rectangle(
        [0, 0, width - 1, height - 1], radius=radius,
        outline=(58, 58, 58, 255), width=1,
    )
    img = Image.alpha_composite(img, border)

    return img


def generate_all(output_dir: str) -> None:
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    for color in ("red", "yellow", "green"):
        render_light(color, on=True).save(out / f"light_{color}_on.png")
        render_light(color, on=False).save(out / f"light_{color}_off.png")
    render_frame().save(out / "frame.png")


if __name__ == "__main__":
    target = Path(__file__).parent / "assets"
    generate_all(str(target))
    print(f"Generated {len(list(target.iterdir()))} assets in {target}")
