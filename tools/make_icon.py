"""Uygulama simgesini üretir (Pillow)."""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
ASSETS.mkdir(exist_ok=True)

SIZE = 256
image = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
draw = ImageDraw.Draw(image)

# Dış çerçeve
draw.rounded_rectangle((8, 8, 248, 248), radius=48, fill="#0b1120", outline="#233554", width=4)
# İç gradyan (yuvarlak maske ile)
layer = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
layer_draw = ImageDraw.Draw(layer)
for y in range(24, 233):
    t = (y - 24) / 208
    r = int(0x3B + (0x63 - 0x3B) * t)
    g = int(0x82 + (0x66 - 0x82) * t)
    b = int(0xF6 + (0xF1 - 0xF6) * t)
    layer_draw.line((24, y, 232, y), fill=(r, g, b, 255))
mask = Image.new("L", (SIZE, SIZE), 0)
ImageDraw.Draw(mask).rounded_rectangle((24, 24, 232, 232), radius=34, fill=255)
image.paste(layer, (0, 0), mask)

draw = ImageDraw.Draw(image)
font_path = Path("C:/Windows/Fonts/arialbd.ttf")
try:
    font = ImageFont.truetype(str(font_path), 104)
except OSError:
    font = ImageFont.load_default()
text = "SC"
box = draw.textbbox((0, 0), text, font=font)
width, height = box[2] - box[0], box[3] - box[1]
draw.text(((SIZE - width) / 2 - box[0], (SIZE - height) / 2 - box[1] - 4), text,
          font=font, fill="#ffffff")

image.save(ASSETS / "icon.png")
image.save(
    ASSETS / "icon.ico",
    sizes=[(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)],
)
print("icons written:", ASSETS / "icon.png", ASSETS / "icon.ico")
