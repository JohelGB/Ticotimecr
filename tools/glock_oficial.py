#!/usr/bin/env python3
"""Baja el catálogo oficial de glockwatches.com (Shopify) a tools/glock_oficial.json."""
import json, re, urllib.request
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/130.0 Safari/537.36"}
out = []
for page in (1, 2, 3):
    try:
        j = json.loads(urllib.request.urlopen(urllib.request.Request(f"https://glockwatches.com/products.json?limit=250&page={page}", headers=UA), timeout=30).read())
    except Exception as e:
        print("error", page, e); break
    if not j.get("products"): break
    for p in j["products"]:
        v = p["variants"][0]
        out.append({"title": p["title"], "handle": p["handle"], "type": p.get("product_type"), "tags": p.get("tags"),
                    "sku": v.get("sku"), "usd": float(v.get("price") or 0), "antes": float(v.get("compare_at_price") or 0),
                    "disponible": any(x.get("available") for x in p["variants"]),
                    "imgs": [i["src"] for i in p.get("images", [])[:4]],
                    "desc": re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", p.get("body_html") or "")).strip()[:1800]})
json.dump(out, open("tools/glock_oficial.json", "w"), indent=1, ensure_ascii=False)
print(len(out), "productos")
