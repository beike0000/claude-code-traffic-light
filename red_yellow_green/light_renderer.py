"""Enhanced traffic-light renderer with glass dome, metal frame, and glow."""
import os
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter

# Light colors — tuned for screen vibrancy
COLORS = {
    "red": {
        "bright": (255, 60, 50),
        "mid":    (200, 40, 35),
        "dim":    (120, 20, 20),
        "off_a":  (55, 22, 22),
        "off_b":  (22, 10, 10),
    },
    "yellow": {
        "bright": (255, 210, 50),
        "mid":    (220, 170, 30),
        "dim":    (160, 120, 20),
        "off_a":  (55, 50, 22),
        "off_b":  (22, 20, 10),
    },
    "green": {
        "bright": (40, 220, 80),
        "mid":    (25, 160, 55),
        "dim":    (15, 110, 35),
        "off_a":  (22, 55, 22),
        "off_b":  (10, 22, 10),
    },
}

FRAME_TOP    = (52, 52, 54)
FRAME_MID    = (38, 38, 40)
FRAME_BOTTOM = (28, 28, 30)

SHADOW_PAD = 10


def _disc(size, fill, alpha=255):
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    ImageDraw.Draw(img).ellipse([0, 0, size - 1, size - 1], fill=fill + (alpha,))
    return img


def _gradient_disc(size, center, edge, ca=255, ea=255):
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    px = img.load()
    cx = cy = size / 2
    r = size / 2
    for y in range(size):
        for x in range(size):
            dx, dy = x - cx, y - cy
            d = (dx * dx + dy * dy) ** 0.5
            if d > r:
                continue
            t = d / r
            t = t * t
            ir = int(center[0] * (1 - t) + edge[0] * t)
            ig = int(center[1] * (1 - t) + edge[1] * t)
            ib = int(center[2] * (1 - t) + edge[2] * t)
            ia = int(ca * (1 - t) + ea * t)
            px[x, y] = (ir, ig, ib, ia)
    return img


def render_light(color: str, on: bool, size: int = 40) -> Image.Image:
    cs = int(size * 1.8)
    canvas = Image.new("RGBA", (cs, cs), (0, 0, 0, 0))
    cfg = COLORS[color]
    off = (cs - size) // 2

    # 1. Multi-layer glow (on only)
    # Render each glow layer at its native size, then downscale to canvas
    if on:
        for radius_mult, alpha in [(2.2, 50), (1.6, 80), (1.3, 100)]:
            gsz = int(size * radius_mult)
            glow = _disc(gsz, cfg["bright"], alpha)
            glow = glow.filter(ImageFilter.GaussianBlur(radius=max(1, int(gsz * 0.3))))
            if glow.size != canvas.size:
                glow = glow.resize(canvas.size, Image.LANCZOS)
            canvas = Image.alpha_composite(canvas, glow)

    # 2. Dark recessed bezel
    bezel = Image.new("RGBA", (cs, cs), (0, 0, 0, 0))
    bd = ImageDraw.Draw(bezel)
    bm = 2
    bd.ellipse(
        [off - bm, off - bm, off + size + bm - 1, off + size + bm - 1],
        fill=(8, 8, 8, 180),
    )
    canvas = Image.alpha_composite(canvas, bezel)

    # 3. Light body — radial gradient
    body = _gradient_disc(
        size,
        cfg["bright"] if on else cfg["off_a"],
        cfg["dim"]    if on else cfg["off_b"],
        ca=255, ea=255,
    )
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).ellipse([0, 0, size - 1, size - 1], fill=255)
    body.putalpha(mask)
    canvas.paste(body, (off, off), body)

    # 4. Glass dome highlight
    dome = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    dome_d = ImageDraw.Draw(dome)
    dome_d.ellipse(
        [size * 0.12, size * 0.08, size * 0.60, size * 0.45],
        fill=(255, 255, 255, 100 if on else 40),
    )
    dome = dome.filter(ImageFilter.GaussianBlur(radius=max(1, size * 0.08)))
    canvas.paste(dome, (off, off), dome)

    # 5. Specular dot
    spec = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    spec_d = ImageDraw.Draw(spec)
    ss = max(3, size // 5)
    sx, sy = int(size * 0.28), int(size * 0.20)
    spec_d.ellipse([sx, sy, sx + ss, sy + ss], fill=(255, 255, 255, 180 if on else 60))
    spec = spec.filter(ImageFilter.GaussianBlur(radius=1))
    canvas.paste(spec, (off, off), spec)

    # 6. Rim
    rim = Image.new("RGBA", (cs, cs), (0, 0, 0, 0))
    rim_d = ImageDraw.Draw(rim)
    rc = cfg["mid"] + (140,) if on else (15, 15, 15, 180)
    rim_d.ellipse(
        [off, off, off + size - 1, off + size - 1],
        outline=rc, width=max(1, size // 24),
    )
    canvas = Image.alpha_composite(canvas, rim)

    return canvas


def _draw_screw(size: int) -> Image.Image:
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse([0, 0, size - 1, size - 1], fill=(30, 30, 32, 255))
    d.ellipse([1, 1, size - 2, size - 2], fill=(40, 40, 42, 255))
    cx, cy = size // 2, size // 2
    hw = max(1, size // 6)
    lw = max(1, size // 5)
    d.line([(cx - hw, cy), (cx + hw, cy)], fill=(20, 20, 22, 255), width=lw)
    d.line([(cx, cy - hw), (cx, cy + hw)], fill=(20, 20, 22, 255), width=lw)
    return img


def render_frame(width: int = 72, height: int = 192, radius: int = 14) -> Image.Image:
    pad = SHADOW_PAD
    W = width + pad * 2
    H = height + pad * 2

    # Drop shadow
    shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rounded_rectangle(
        [pad - 1, pad + 2, pad + width, pad + height + 2],
        radius=radius, fill=(0, 0, 0, 120),
    )
    shadow = shadow.filter(ImageFilter.GaussianBlur(radius=4))

    # Metal body
    body = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(body)
    for y in range(height):
        t = y / max(height - 1, 1)
        if t < 0.3:
            lt = t / 0.3
            c = tuple(int(FRAME_TOP[i] * (1 - lt) + FRAME_MID[i] * lt) for i in range(3))
        else:
            lt = (t - 0.3) / 0.7
            c = tuple(int(FRAME_MID[i] * (1 - lt) + FRAME_BOTTOM[i] * lt) for i in range(3))
        d.line([(pad, pad + y), (pad + width, pad + y)], fill=c + (255,))

    # Rounded mask
    mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mask).rounded_rectangle(
        [pad, pad, pad + width - 1, pad + height - 1],
        radius=radius, fill=255,
    )
    body.putalpha(mask)

    # Top bevel highlight
    bevel = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    bd = ImageDraw.Draw(bevel)
    for i in range(3):
        bd.rounded_rectangle(
            [pad + i, pad + i, pad + width - 1 - i, pad + height - 1 - i],
            radius=max(0, radius - i),
            outline=(255, 255, 255, 25 - i * 8),
        )
    body = Image.alpha_composite(body, bevel)

    # Border
    border = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(border).rounded_rectangle(
        [pad, pad, pad + width - 1, pad + height - 1],
        radius=radius, outline=(20, 20, 22, 255), width=1,
    )
    body = Image.alpha_composite(body, border)

    # Decorative screws
    for sx, sy in [
        (pad + 10,         pad + 10),
        (pad + width - 10, pad + 10),
        (pad + 10,         pad + height - 10),
        (pad + width - 10, pad + height - 10),
    ]:
        screw = _draw_screw(6)
        body.paste(screw, (sx - 3, sy - 3), screw)

    return Image.alpha_composite(shadow, body)


def generate_all(output_dir: str) -> None:
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    for color in ("red", "yellow", "green"):
        for state in ("on", "off"):
            img = render_light(color, on=(state == "on"))
            img.save(out / f"light_{color}_{state}.png")
    render_frame().save(out / "frame.png")


if __name__ == "__main__":
    target = Path(__file__).parent / "assets"
    generate_all(str(target))
    print(f"Generated {len(list(target.iterdir()))} assets in {target}")
