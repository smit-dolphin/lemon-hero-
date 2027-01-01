"""Cuts packet fronts out of the character sheets and draws the cured labels."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
SHEETS = ROOT / "charecters"
OUT = ROOT / "prototype/assets/textures"

# name: (sheet, crop box in sheet pixels)
FRONTS = {
    "chips": ("sunny_chips_sheet.jpg", (100, 196, 338, 548)),
    "bhakharvadi": ("bhakharvadi_sheet.jpg", (92, 200, 352, 570)),
    "twisty": ("twisty_crunch_sheet.jpg", (97, 182, 340, 567)),
    "noodles": ("instant_noodles_sheet.jpg", (72, 262, 368, 516)),
    "noodle_family": ("instant_noodles_wide_sheet.jpg", (112, 82, 558, 296)),
    "biscuit": ("devil biscuit.jpg", (1135, 1070, 3222, 3065)),
}
# name: (healthy food, background colour)
CURED = {
    "chips": ("ROASTED\nMAKHANA", (70, 170, 80)),
    "bhakharvadi": ("STEAMED\nDHOKLA", (90, 175, 70)),
    "twisty": ("CARROT\nSTICKS", (60, 165, 100)),
    "noodles": ("VEGGIE\nPOHA", (80, 180, 90)),
    "noodle_family": ("VEGGIE\nUPMA", (80, 180, 90)),
    "biscuit": ("FRUIT AND\nNUTS", (65, 160, 85)),
    "madfizzy": ("COCONUT\nWATER", (60, 170, 110)),
}

for name, (sheet, box) in FRONTS.items():
    Image.open(SHEETS / sheet).convert("RGB").crop(box).resize((512, 512), Image.LANCZOS).save(OUT / f"{name}.jpg", quality=90)

font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 66)
for name, (food, colour) in CURED.items():
    img = Image.new("RGB", (512, 512), colour)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((36, 28, 476, 200), 40, fill=(255, 250, 230))
    d.multiline_text((256, 114), food, font=font, fill=(40, 120, 50), anchor="mm", align="center")
    for x in (176, 336):  # happy eyes
        d.ellipse((x - 34, 240, x + 34, 320), fill=(20, 20, 30))
        d.ellipse((x - 12, 252, x + 10, 274), fill=(255, 255, 255))
    d.chord((180, 290, 332, 420), 0, 180, fill=(90, 30, 40))
    for x in (110, 402):
        d.ellipse((x - 30, 328, x + 30, 362), fill=(255, 150, 140))
    img.save(OUT / f"{name}_cured.jpg", quality=90)
