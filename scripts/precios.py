"""Descarga el precio de NVDA (USD) y el cambio USD/CHF y los guarda en prices.json."""
import json, urllib.request, datetime, sys

UA = {"User-Agent": "Mozilla/5.0"}

def yahoo(sym):
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}?range=5d&interval=1d"
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=20) as r:
        m = json.load(r)["chart"]["result"][0]["meta"]
    price = m["regularMarketPrice"]
    prev = m.get("chartPreviousClose") or m.get("previousClose") or price
    return price, (price / prev - 1) * 100 if prev else 0.0

def stooq(sym):
    url = f"https://stooq.com/q/l/?s={sym}&f=sd2t2c&h&e=csv"
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=20) as r:
        line = r.read().decode().strip().splitlines()[1].split(",")
    return float(line[4]), None

def get(ysym, ssym):
    try:
        return yahoo(ysym)
    except Exception as e:
        print("yahoo falló", ysym, e, file=sys.stderr)
        return stooq(ssym)

out = {"t": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")}
p, c = get("NVDA", "nvda.us")
out["nvda"] = {"usd": round(p, 4), "chg": None if c is None else round(c, 2)}
fx, _ = get("USDCHF=X", "usdchf")
out["usdchf"] = round(fx, 5)
json.dump(out, open("prices.json", "w"), indent=1)
print(out)
