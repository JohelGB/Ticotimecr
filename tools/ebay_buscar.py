#!/usr/bin/env python3
"""Busca relojes nuevos (Cómpralo ya) en eBay y guarda el HTML de cada búsqueda en tools/ebay_tmp/."""
import os, re, time, urllib.request, urllib.parse
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
for q in [x for x in open("tools/ebay_buscar.txt").read().splitlines() if x.strip()]:
    u = "https://www.ebay.com/sch/i.html?" + urllib.parse.urlencode({"_nkw": q, "LH_ItemCondition": "1000", "LH_BIN": "1", "_ipg": "120", "LH_PrefLoc": "1"})
    try:
        r = urllib.request.Request(u, headers={"User-Agent": UA, "Accept-Language": "en-US,en;q=0.9", "Accept": "text/html"})
        h = urllib.request.urlopen(r, timeout=30).read().decode("utf-8", "ignore")
        open("tools/ebay_tmp/" + re.sub(r"\W+", "_", q) + ".html", "w").write(h)
        print(q, len(h), len(set(re.findall(r"/itm/(\d{12})", h))), flush=True)
    except Exception as e:
        print(q, e, flush=True)
    time.sleep(4)
