#!/usr/bin/env python3
import io, urllib.request
from PIL import Image, ImageDraw
items = [x.split(",") for x in open("tools/fossil_ebay2.txt").read().strip().split(";")]
W, C = 260, 6
R = (len(items) + C - 1) // C
hoja = Image.new("RGB", (W * C, (W + 30) * R), "white"); dr = ImageDraw.Draw(hoja)
for i, (m, k, iid, tot, g) in enumerate(items):
    x, y = (i % C) * W, (i // C) * (W + 30)
    try:
        u = f"https://i.ebayimg.com/images/g/{g}/s-l500.jpg"
        im = Image.open(io.BytesIO(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=20).read())).convert("RGB")
        im.thumbnail((W - 10, W - 10)); hoja.paste(im, (x + 5, y + 5))
    except Exception as e:
        dr.text((x + 10, y + 100), str(e)[:30], fill="red")
    dr.text((x + 8, y + W + 6), f"{i+1}. {m} {k} ${tot}", fill="black")
hoja.save("tools/hoja_fotos.jpg", quality=80)
