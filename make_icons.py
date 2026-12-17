#!/usr/bin/env python3
"""Generate PWA icons from logo.jpg"""
import os
from PIL import Image

os.chdir(os.path.dirname(os.path.abspath(__file__)))
os.makedirs("icons", exist_ok=True)

src = Image.open("logo.jpg").convert("RGB")

def square_crop(img):
    w, h = img.size
    s = min(w, h)
    left = (w - s) // 2
    top = (h - s) // 2
    return img.crop((left, top, left + s, top + s))

sq = square_crop(src)

# Standard icons
sq.resize((192, 192), Image.LANCZOS).save("icons/icon-192.png", optimize=True)
sq.resize((512, 512), Image.LANCZOS).save("icons/icon-512.png", optimize=True)
sq.resize((180, 180), Image.LANCZOS).save("icons/apple-touch-icon.png", optimize=True)

# Maskable icon: brand-red background, logo at 76% centered (safe zone)
bg = Image.new("RGB", (512, 512), (225, 29, 46))
inner = sq.resize((390, 390), Image.LANCZOS)
bg.paste(inner, (61, 61))
bg.save("icons/maskable-512.png", optimize=True)

for f in sorted(os.listdir("icons")):
    p = os.path.join("icons", f)
    print(f, os.path.getsize(p), "bytes")
print("done")