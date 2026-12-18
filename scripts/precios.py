"""Descarga el precio de NVDA y TTWO (USD) y el cambio USD/CHF y los guarda en prices.json."""
import json, urllib.request, datetime, sys, time

UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/124 Safari/537.36",
      "Accept": "application/json,text/plain,*/*", "Accept-Language": "en-US,en;q=0.9"}

def fetch(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
        return r.read().decode()

def yahoo(sym):
    last = None
    for host in ("query1", "query2", "query1", "query2"):
        try:
            m = json.loads(fetch(f"https://{host}.finance.yahoo.com/v8/finance/chart/{sym}?range=1d&interval=1d"))["chart"]["result"][0]["meta"]
            p = m["regularMarketPrice"]; prev = m.get("previousClose") or m.get("chartPreviousClose")
            return p, round((p / prev - 1) * 100, 2) if prev else None
        except Exception as e:
            last = e; print("yahoo", host, sym, e, file=sys.stderr); time.sleep(3)
    raise last

def nasdaq(sym):
    d = json.loads(fetch(f"https://api.nasdaq.com/api/quote/{sym}/info?assetclass=stocks"))["data"]["primaryData"]
    p = float(d["lastSalePrice"].replace("$", "").replace(",", ""))
    pct = d.get("percentageChange", "").replace("%", "").replace("+", "")
    return p, float(pct) if pct else None

def stooq(sym):
    l = fetch(f"https://stooq.com/q/l/?s={sym.lower()}.us&f=sd2t2ohlcp&h&e=csv").strip().splitlines()[1].split(",")
    p = float(l[6]); prev = float(l[7]) if len(l) > 7 and l[7] not in ("", "N/D") else None
    return p, round((p / prev - 1) * 100, 2) if prev else None

def frankfurter():
    return json.loads(fetch("https://api.frankfurter.app/latest?from=USD&to=CHF"))["rates"]["CHF"], None

def first(*fns):
    for f in fns:
        try:
            return f()
        except Exception as e:
            print("falló", f, e, file=sys.stderr)
    raise SystemExit("sin datos")

p, c = first(lambda: yahoo("NVDA"), lambda: nasdaq("NVDA"), lambda: stooq("NVDA"))
time.sleep(10)
try:
    tp, tc = first(lambda: yahoo("TTWO"), lambda: stooq("TTWO"), lambda: nasdaq("TTWO"))
except SystemExit:
    tp = None
fx, _ = first(lambda: yahoo("USDCHF=X"), frankfurter)
out = {"t": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
       "nvda": {"usd": round(p, 4), "chg": c}, "usdchf": round(fx, 5)}
if tp:
    out["ttwo"] = {"usd": round(tp, 4), "chg": tc}
else:
    try:
        old = json.load(open("prices.json")).get("ttwo")
        if old: out["ttwo"] = old
    except Exception:
        pass
json.dump(out, open("prices.json", "w"), indent=1)
print(out)
