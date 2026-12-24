"""Descarga el precio de NVDA y TTWO (USD) y el cambio USD/CHF y los guarda en prices.json.

Nunca falla: si un proveedor no responde, conserva el último precio guardado
(así GitHub no manda un correo por cada fallo puntual).
"""
import json, urllib.request, datetime, sys, time

UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Safari/605.1.15",
      "Accept": "application/json,text/plain,*/*", "Accept-Language": "en-US,en;q=0.9"}
NASDAQ = dict(UA, Origin="https://www.nasdaq.com", Referer="https://www.nasdaq.com/")

def fetch(url, headers=UA):
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=20) as r:
        return r.read().decode()

def pct(p, prev):
    return round((p / prev - 1) * 100, 2) if prev else None

def yahoo_spark(syms):
    """Una sola petición para todos los símbolos."""
    out = {}
    for host in ("query1", "query2"):
        try:
            j = json.loads(fetch(f"https://{host}.finance.yahoo.com/v7/finance/spark?symbols={','.join(syms)}&range=1d&interval=1d"))
            for r in j["spark"]["result"]:
                m = r["response"][0]["meta"]
                out[r["symbol"]] = (m["regularMarketPrice"], pct(m["regularMarketPrice"], m.get("chartPreviousClose") or m.get("previousClose")))
            return out
        except Exception as e:
            print("yahoo spark", host, e, file=sys.stderr); time.sleep(5)
    return out

def yahoo(sym):
    m = json.loads(fetch(f"https://query2.finance.yahoo.com/v8/finance/chart/{sym}?range=1d&interval=1d"))["chart"]["result"][0]["meta"]
    p = m["regularMarketPrice"]
    return p, pct(p, m.get("previousClose") or m.get("chartPreviousClose"))

def nasdaq(sym):
    d = json.loads(fetch(f"https://api.nasdaq.com/api/quote/{sym}/info?assetclass=stocks", NASDAQ))["data"]["primaryData"]
    p = float(d["lastSalePrice"].replace("$", "").replace(",", ""))
    c = d.get("percentageChange", "").replace("%", "").replace("+", "")
    return p, float(c) if c else None

def frankfurter():
    return json.loads(fetch("https://api.frankfurter.app/latest?from=USD&to=CHF"))["rates"]["CHF"], None

def first(*fns):
    for f in fns:
        try:
            return f()
        except Exception as e:
            print("falló", getattr(f, "__name__", f), e, file=sys.stderr)
            time.sleep(3)
    return None

try:
    old = json.load(open("prices.json"))
except Exception:
    old = {}

spark = yahoo_spark(["NVDA", "TTWO", "USDCHF=X"])
nv = spark.get("NVDA") or first(lambda: nasdaq("NVDA"), lambda: yahoo("NVDA"))
tt = spark.get("TTWO") or first(lambda: nasdaq("TTWO"), lambda: yahoo("TTWO"))
fx = spark.get("USDCHF=X") or first(frankfurter, lambda: yahoo("USDCHF=X"))

if not (nv or tt or fx):
    print("::warning::Sin precios nuevos; se conservan los anteriores")
    sys.exit(0)

out = dict(old)
if nv or tt: out["t"] = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
if nv: out["nvda"] = {"usd": round(nv[0], 4), "chg": nv[1]}
if tt: out["ttwo"] = {"usd": round(tt[0], 4), "chg": tt[1]}
if fx: out["usdchf"] = round(fx[0], 5)
json.dump(out, open("prices.json", "w"), indent=1)
print(out)
