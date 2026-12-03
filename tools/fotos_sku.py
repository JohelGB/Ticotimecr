#!/usr/bin/env python3
"""Baja fotos de Invicta Stores para una lista 'clave consulta' (tools/fotos_sku.txt) a la carpeta fotos_sku/.
No toca la página: el workflow las sube a la rama 'fotos-sku'."""
import io, json, os, sys, urllib.parse, urllib.request
from PIL import Image
UA = {"User-Agent": "Mozilla/5.0"}
get = lambda u: urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=40).read()
def img(q):
    j = json.loads(get("https://www.invictastores.com/search/suggest.json?q=" + urllib.parse.quote(q) + "&resources[type]=product&resources[limit]=5"))
    P = j["resources"]["results"].get("products", [])
    if q.isdigit(): P = [x for x in P if q in x["title"] + x["handle"]]
    for p in P:
        d = json.loads(get("https://www.invictastores.com/products/" + p["handle"] + ".js"))
        if d.get("images"):
            u = d["images"][0]; u = "https:" + u if u.startswith("//") else u
            return u.split("?")[0] + "?width=900", p["title"]
    return None, None
os.makedirs("fotos_sku", exist_ok=True)
for line in open("tools/fotos_sku.txt", encoding="utf8"):
    line = line.strip()
    if not line or line.startswith("#"): continue
    k, q = line.split(None, 1)
    try:
        u, t = img(q)
        if not u: print("SIN FOTO", k, q); continue
        im = Image.open(io.BytesIO(get(u))).convert("RGB"); im.thumbnail((700, 700)); im.save(f"fotos_sku/{k}.jpg", quality=88)
        print("ok", k, q, "->", t)
    except Exception as e: print("FALLO", k, q, e)
