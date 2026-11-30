"""Crop the empty page background below each captured window."""
import glob
from PIL import Image
for f in sorted(glob.glob("img/s*.jpg")):
    im = Image.open(f).convert("RGB")
    w, h = im.size
    bottom = h
    for y in range(h - 1, 0, -1):
        if im.getpixel((w // 2, y))[0] < 150:  # dark terminal body
            bottom = y + 18
            break
    im.crop((10, 10, w - 10, min(h, bottom))).save(f.replace(".jpg", ".png"))
    print(f, im.size, "->", bottom)
