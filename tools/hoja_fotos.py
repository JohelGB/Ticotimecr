#!/usr/bin/env python3
"""Arma una hoja de contacto (tools/hoja_fotos.jpg) con la primera foto de cada ASIN de un json."""
import json, sys, io, urllib.request
from PIL import Image, ImageDraw
d = json.load(open(sys.argv[1]))
items = [(a, v) for a, v in d.items() if v.get("price") and v.get("imgs")]
W, C = 260, 6
R = (len(items) + C - 1) // C
hoja = Image.new("RGB", (W * C, (W + 30) * R), "white")
dr = ImageDraw.Draw(hoja)
for i, (a, v) in enumerate(items):
    x, y = (i % C) * W, (i // C) * (W + 30)
    try:
        u = v["imgs"][0].replace("_AC_SL1500_", "_AC_SL400_")
        im = Image.open(io.BytesIO(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=20).read())).convert("RGB")
        im.thumbnail((W - 10, W - 10)); hoja.paste(im, (x + 5, y + 5))
    except Exception as e:
        dr.text((x + 10, y + 100), str(e)[:30], fill="red")
    dr.text((x + 8, y + W + 6), f"{i+1}. {a} ${v['price']}", fill="black")
hoja.save("tools/hoja_fotos.jpg", quality=80)
print(len(items))
