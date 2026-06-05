"""Generate a traffic-light .ico for the system tray."""
from PIL import Image, ImageDraw

SIZE = 64
PAD = 6
LIGHT_R = 7
GAP = 4
COLORS = [(200, 50, 50), (220, 190, 40), (50, 190, 70)]

img = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
d = ImageDraw.Draw(img)

# Frame
d.rounded_rectangle([PAD, PAD, SIZE - PAD, SIZE - PAD], radius=8,
                     fill=(40, 40, 42, 255), outline=(60, 60, 62, 255), width=1)

# Lights
cx = SIZE // 2
start_y = PAD + 12
for i, color in enumerate(COLORS):
    cy = start_y + i * (LIGHT_R * 2 + GAP)
    d.ellipse([cx - LIGHT_R, cy - LIGHT_R, cx + LIGHT_R, cy + LIGHT_R], fill=color)

out = "assets/tray_icon.ico"
img.save(out, format="ICO", sizes=[(16, 16), (32, 32), (64, 64)])
print(f"Icon saved: {out}")
