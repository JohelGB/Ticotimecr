import re, json, urllib.request
UA="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36"
def get(u): return urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":UA}),timeout=25).read().decode("utf-8","ignore")
for h in ["invicta-wildflower-women-s-watch-32mm-pf20587-48916","invicta-speedway-women-s-watch-34mm-gold-steel-49088","invicta-specialty-fortitude-mens-watch-45mm-gold-37145"]:
    try:
        d=json.loads(get(f"https://invictastores.com/products/{h}.js"))
        print(h, [(v["price"],v.get("compare_at_price"),v["available"]) for v in d["variants"]])
        p=get(f"https://invictastores.com/products/{h}")
        for pat in [r'og:price:amount" content="([^"]+)', r'"price":\s*"?([\d.]+)', r'class="[^"]*price[^"]*"[^>]*>\s*\$([\d.,]+)', r'(\d+% OFF[^<]{0,60})', r'([Cc]ode[^<]{0,80})']:
            print("  ",pat[:20], re.findall(pat,p)[:4])
    except Exception as e: print(h,"ERR",e)
