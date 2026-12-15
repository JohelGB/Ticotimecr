#!/usr/bin/env python3
"""Actualiza todos los días los precios de los relojes POR ENCARGO (window.ENCARGOS_FIJOS en public/disponibles.js).
Corre en GitHub Actions a las 6:00 am de Costa Rica (.github/workflows/encargos-precios.yml).

Para cada reloj revisa su tienda (src):
  - invictastores.com → precio del producto (Shopify, /products/<handle>.js) y si está disponible.
  - amazon.com        → precio y disponibilidad de la página del producto (mismo lector que ofertas.py).
  - ebay.com          → precio del anuncio y si sigue activo.
y recalcula el precio en colones con la fórmula de siempre:
  Invicta: redondeo_arriba_500( (usd_pagado + 12.99 envío + 5.99 protección) × 1.07 × TC + 4000 + ganancia )
  Amazon / eBay: redondeo_arriba_500( usd × 1.07 × TC + 4000 + ganancia )
  ganancia: la del campo ganancia del reloj; si no tiene, por rango del usd_pagado:
            <43 → 12000 · 43-60 → 14500 · 60-100 → 18000 · 100-200 → 22000 · 200-350 → 30000 · ≥350 → 40000 (G-Shock mínimo 25000)
  Invicta: si la página anuncia "NN% OFF - Code" se aplica como cupon:NN → usd_pagado = usd × (1 - N/100) y "antes" = el precio sin cupón.
Si un reloj ya no está a la venta lo marca agotado:true (la página lo oculta); si vuelve, se lo quita.
Por seguridad NO cambia un precio que suba o baje más de 60 % de una vez (lo anota en el reporte para revisarlo a mano).
Deja el resumen en tools/encargos_reporte.json.
"""
import datetime, json, math, os, random, re, sys, time, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from ofertas import fetch as amazon_fetch, parse as amazon_parse, FALLOS  # noqa: E402

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36"
CR = datetime.timezone(datetime.timedelta(hours=-6))
TC, TAX, TRAIDA = 462, 1.07, 4000
ENVIO_INVICTA, PROTECCION = 12.99, 5.99
MAX_CAMBIO = 0.6
DISP = os.path.join(ROOT, "public/disponibles.js")
EST = os.path.join(ROOT, "tools/encargos_estado.json")
REP = os.path.join(ROOT, "tools/encargos_reporte.json")


def g_tier(u, brand):
    g = 12000 if u < 43 else 14500 if u < 60 else 18000 if u < 100 else 22000 if u < 200 else 30000 if u < 350 else 40000
    return max(g, 25000) if brand == "G-Shock" else g


def r500(x):
    return int(math.ceil(x / 500.0) * 500)


def precio(tienda, usd, ganancia, brand, cupon=0):
    pagado = usd * (1 - cupon / 100.0)
    g = ganancia if ganancia is not None else g_tier(pagado, brand)
    base = (pagado + ENVIO_INVICTA + PROTECCION) if tienda == "invicta" else pagado
    p = r500(base * TAX * TC + TRAIDA + g)
    antes = None
    if cupon:
        g2 = ganancia if ganancia is not None else g_tier(usd, brand)
        antes = r500((usd + ENVIO_INVICTA + PROTECCION) * TAX * TC + TRAIDA + g2)
    return p, antes


def get(url, timeout=25):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "en-US,en;q=0.9"})
    return urllib.request.urlopen(req, timeout=timeout).read().decode("utf-8", "ignore")


def invicta(src):
    m = re.search(r"/products/([^/?#]+)", src)
    if not m:
        return None
    h = m.group(1)
    try:
        d = json.loads(get(f"https://invictastores.com/products/{h}.js"))
    except urllib.error.HTTPError as e:
        return {"ok": True, "available": False} if e.code == 404 else None
    except Exception:
        return None
    vs = [v for v in d.get("variants", []) if v.get("available")]
    if not vs:
        return {"ok": True, "available": False}
    out = {"ok": True, "available": True, "price": min(v["price"] for v in vs) / 100.0, "cupon": 0}
    # cupón que la tienda anuncia en la página del producto, p. ej. "40% OFF - Code: WATCH40"
    try:
        page = get(f"https://invictastores.com/products/{h}")
        c = re.search(r"(\d{1,2})% OFF - Code", page)
        if c:
            out["cupon"] = int(c.group(1))
    except Exception:
        out["cupon"] = None  # no se pudo leer la página: se deja el cupón que tenía
    return out


def ebay(src):
    try:
        h = get(src)
    except urllib.error.HTTPError as e:
        return {"ok": True, "available": False} if e.code in (404, 410) else None
    except Exception:
        return None
    low = h.lower()
    if "this listing was ended" in low or "this listing has ended" in low or "no longer available" in low[:200000]:
        return {"ok": True, "available": False}
    m = (re.search(r'itemprop="price"[^>]*content="([\d.]+)"', h) or re.search(r'"price"\s*:\s*\{\s*"value"\s*:\s*"?([\d.]+)', h)
         or re.search(r'class="x-price-primary"[^>]*>.*?\$([\d,]+\.\d{2})', h, re.S))
    if not m:
        return None
    return {"ok": True, "available": True, "price": float(m.group(1).replace(",", ""))}


AMAZON_POR_DIA = 100  # Amazon frena si se le piden muchas páginas seguidas: se revisan por turnos (todos en ~3 días)


def amazon(src):
    m = re.search(r"/dp/([A-Z0-9]{10})", src)
    if not m:
        return None
    h = amazon_fetch(m.group(1))
    time.sleep(random.uniform(2.5, 5.0))
    if h is None:
        return None
    d = amazon_parse(h)
    if not d.get("ok"):
        return None
    if d.get("price") is None:
        # solo se da por agotado si la página lo dice claramente; si no, es una página rara: no se toca
        if re.search(r"currently unavailable|no disponible por el momento", h, re.I):
            return {"ok": True, "available": False}
        return None
    return {"ok": True, "available": bool(d.get("available")), "price": d.get("price")}


def campo(e, k, num=True):
    m = re.search(rf"\b{k}:(\"[^\"]*\"|[\d.]+|true|false)", e)
    if not m:
        return None
    v = m.group(1)
    return v.strip('"') if not num else (float(v) if re.match(r"[\d.]+$", v) else v)


def poner(e, k, v):
    """Cambia o agrega k:v en el texto de una entrada (v ya formateado) o lo quita si v es None."""
    if v is None:
        return re.sub(rf",\s*{k}:(\"[^\"]*\"|[\d.]+|true|false)", "", e)
    if re.search(rf"\b{k}:", e):
        return re.sub(rf"\b{k}:(\"[^\"]*\"|[\d.]+|true|false)", f"{k}:{v}", e, count=1)
    return re.sub(r"(price:\d+)", rf"\1, {k}:{v}", e, count=1)


def main():
    t0 = time.time()
    s = open(DISP, encoding="utf-8").read()
    a = s.index("window.ENCARGOS_FIJOS")
    b = s.index("];", a)
    blk = s[a:b]
    ents = re.findall(r'\{id:"[^"]+".*?\}', blk, re.S)
    est = json.load(open(EST)) if os.path.exists(EST) else {}
    rep = {"fecha": datetime.datetime.now(CR).strftime("%Y-%m-%d %H:%M"), "revisados": 0, "sin_revisar": 0,
           "subieron": [], "bajaron": [], "agotados": [], "volvieron": [], "a_revisar": []}
    nuevo_blk = blk
    am = [campo(e, "id", num=False) for e in ents if "amazon." in (campo(e, "src", num=False) or "")]
    off = est.get("_amazon_offset", 0) % max(len(am), 1)
    turno = set((am[off:] + am[:off])[:AMAZON_POR_DIA])
    est["_amazon_offset"] = off + AMAZON_POR_DIA
    for e in ents:
        rid = campo(e, "id", num=False)
        src = campo(e, "src", num=False) or ""
        tienda = campo(e, "tienda", num=False) or ("invicta" if "invictastores.com" in src else "amazon" if "amazon." in src else "ebay" if "ebay." in src else "")
        brand = campo(e, "brand", num=False) or ""
        name = campo(e, "name", num=False) or rid
        usd, price = campo(e, "usd"), int(campo(e, "price") or 0)
        gan = campo(e, "ganancia")
        gan = int(gan) if isinstance(gan, float) else None
        cupon = campo(e, "cupon")
        cupon = int(cupon) if isinstance(cupon, float) else 0
        agot = campo(e, "agotado", num=False) == "true"
        if tienda == "amazon" and rid not in turno:
            continue  # le toca otro día
        try:
            d = invicta(src) if tienda == "invicta" else amazon(src) if tienda == "amazon" else ebay(src) if tienda == "ebay" else None
        except Exception as ex:  # nunca botar la corrida por un reloj
            print(rid, "error", ex, flush=True)
            d = None
        if tienda != "amazon":
            time.sleep(random.uniform(0.4, 1.0))
        if not d:
            rep["sin_revisar"] += 1
            continue
        rep["revisados"] += 1
        e2 = e
        if not d["available"] or d.get("price") is None:
            if not agot:
                e2 = poner(e2, "agotado", "true")
                rep["agotados"].append(name)
        else:
            if agot:
                e2 = poner(e2, "agotado", None)
                rep["volvieron"].append(name)
            new_usd = d["price"]
            if tienda == "ebay":
                # en eBay el usd guardado incluye el envío: se mueve solo con el cambio del precio del anuncio
                prev_item = est.get(rid)
                est[rid] = new_usd
                new_usd = round(usd + (new_usd - prev_item), 2) if prev_item is not None else usd
            new_cupon = cupon
            if tienda == "invicta" and d.get("cupon") is not None:
                new_cupon = d["cupon"]
            if usd and (abs(new_usd - usd) > 0.009 or new_cupon != cupon):
                np, antes = precio(tienda, new_usd, gan, brand, new_cupon)
                if price and abs(np - price) / price > MAX_CAMBIO:
                    rep["a_revisar"].append({"reloj": name, "id": rid, "antes": price, "nuevo": np, "usd": [usd, new_usd]})
                else:
                    e2 = poner(e2, "usd", f"{new_usd:g}")
                    e2 = poner(e2, "price", str(np))
                    e2 = poner(e2, "cupon", str(new_cupon) if new_cupon else None)
                    e2 = poner(e2, "antes", str(antes) if (new_cupon and antes) else None)
                    if np != price:
                        rep["subieron" if np > price else "bajaron"].append({"reloj": name, "antes": price, "ahora": np})
        if e2 != e:
            nuevo_blk = nuevo_blk.replace(e, e2, 1)
    if nuevo_blk != blk:
        open(DISP, "w", encoding="utf-8").write(s[:a] + nuevo_blk + s[b:])
    json.dump(est, open(EST, "w"), indent=0, sort_keys=True)
    json.dump(rep, open(REP, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"revisados {rep['revisados']} · sin revisar {rep['sin_revisar']} · suben {len(rep['subieron'])} · bajan {len(rep['bajaron'])} · "
          f"agotados {len(rep['agotados'])} · volvieron {len(rep['volvieron'])} · a revisar {len(rep['a_revisar'])} · {time.time()-t0:.0f}s")


if __name__ == "__main__":
    main()
