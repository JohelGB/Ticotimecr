#!/usr/bin/env python3
"""Busca relojes FOSSIL en Amazon (corre en GitHub Actions) y guarda tools/fossil_amazon.json:
ASIN, título, precio USD, precio de lista, disponibilidad, modelo, imágenes y viñetas."""
import json, re, time, urllib.request, urllib.parse, sys, os
MUJER = os.environ.get("MUJER") == "1"
QS = [q.strip() for q in os.environ.get("QUERIES", "").split("|") if q.strip()]
SALIDA = os.environ.get("SALIDA") or ("tools/fossil_amazon_mujer.json" if MUJER else "tools/fossil_amazon.json")
FILTRO = [f.lower() for f in os.environ.get("FILTRO", "").split("|") if f]
sys.path.insert(0, 'tools')
from ofertas import parse, fetch, UA
ASINS = []
def get(u):
    r = urllib.request.Request(u, headers={"User-Agent": UA, "Accept-Language": "en-US,en;q=0.9", "Accept": "text/html"})
    return urllib.request.urlopen(r, timeout=25).read().decode("utf-8", "ignore")
extra = []
for q in QS or (["fossil watch women", "fossil watches for women", "fossil women watch rose gold", "fossil jacqueline watch", "fossil carlie watch"] if MUJER else ["fossil watch men", "fossil watch women", "fossil watches for men", "fossil watches for women"]):
    for page in ((1,) if QS else (1, 2)):
        try:
            h = get("https://www.amazon.com/s?" + urllib.parse.urlencode({"k": q, "page": page}))
            for a in re.findall(r'data-asin="(B0[A-Z0-9]{8})"', h):
                if a not in ASINS: ASINS.append(a)
            print(q, page, len(ASINS), flush=True)
        except Exception as e:
            print("busqueda", q, e, flush=True)
        time.sleep(25 if QS else 2)
for a in reversed(extra):
    if a in ASINS: ASINS.remove(a)
    ASINS.insert(0, a)
out = json.load(open(SALIDA)) if (QS and os.path.exists(SALIDA)) else {}
for a in ASINS[:90]:
    if a in out: continue
    h = fetch(a)
    if not h: continue
    d = parse(h)
    if FILTRO and not any(f in d.get("title", "").lower() for f in FILTRO): continue
    if not d.get("ok") or "fossil" not in d.get("title", "").lower() or (MUJER and "men's" in d.get("title","").lower().replace("women's","")): continue
    imgs = re.findall(r'"hiRes":"(https://m\.media-amazon\.com/images/I/[^"]+)"', h)
    seen = []; [seen.append(i) for i in imgs if i not in seen]
    bl = re.sub(r"<[^>]+>", "\n", h[h.find('id="feature-bullets"'):][:15000]) if 'id="feature-bullets"' in h else ""
    bullets = [re.sub(r"\s+", " ", x).strip() for x in bl.split("\n") if len(x.strip()) > 25][:8]
    m = re.search(r"Item model number\s*</span>\s*<span[^>]*>\s*([^<]+)", h) or re.search(r"Item model number[^<]*</th>\s*<td[^>]*>\s*([^<]+)", h)
    d.update({"imgs": seen[:5], "bullets": bullets, "model": (m.group(1).strip() if m else "")})
    out[a] = d
    json.dump(out, open(SALIDA, "w"), indent=1, ensure_ascii=False)
    time.sleep(1.5)
json.dump(out, open(SALIDA, "w"), indent=1, ensure_ascii=False)
print(len(out), "relojes FOSSIL")
