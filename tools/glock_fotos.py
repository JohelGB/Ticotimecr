#!/usr/bin/env python3
"""Baja la foto principal (y 2 extra) de cada reloj GLOCK de tools/glock_amazon.json a public/assets/glock/."""
import json, os, re, urllib.request
os.makedirs("public/assets/glock", exist_ok=True)
d = json.load(open("tools/glock_amazon.json"))
for a, x in d.items():
    if "atch" not in x.get("title", ""): continue
    for i, u in enumerate(x.get("imgs", [])[:3]):
        f = f"public/assets/glock/{a}_{i}.jpg"
        if os.path.exists(f): continue
        u = re.sub(r"\._[^/]*_\.jpg$", "._AC_SL900_.jpg", u)
        try:
            open(f, "wb").write(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=30).read())
        except Exception as e: print("fallo", a, i, e)
print(len(os.listdir("public/assets/glock")), "fotos")
