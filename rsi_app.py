#!/usr/bin/env python3
"""RSI viewer: shows the hourly, daily and weekly RSI (14) for a stock ticker.

Run:  python3 rsi_app.py   then open http://localhost:8000
Needs only Python 3 (no extra packages). Prices come from Yahoo Finance.
"""
import json
import sys
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PERIOD = 14
TIMEFRAMES = {  # name: (Yahoo interval, how much history to fetch)
    "hourly": ("1h", "3mo"),
    "daily": ("1d", "2y"),
    "weekly": ("1wk", "10y"),
}


def fetch_closes(ticker, interval, rng):
    url = (
        "https://query1.finance.yahoo.com/v8/finance/chart/"
        + urllib.parse.quote(ticker)
        + f"?interval={interval}&range={rng}"
    )
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=15) as resp:
        data = json.load(resp)
    result = (data.get("chart") or {}).get("result")
    if not result:
        raise ValueError("Ticker not found")
    r = result[0]
    times = r.get("timestamp") or []
    closes = r["indicators"]["quote"][0].get("close") or []
    pairs = [(t, c) for t, c in zip(times, closes) if c is not None]
    return r["meta"], pairs


def rsi(closes, period=PERIOD):
    """Wilder's RSI. Returns a list aligned with closes (None until enough data)."""
    out = [None] * len(closes)
    if len(closes) <= period:
        return out
    gains = losses = 0.0
    for i in range(1, period + 1):
        change = closes[i] - closes[i - 1]
        gains += max(change, 0)
        losses += max(-change, 0)
    avg_gain, avg_loss = gains / period, losses / period

    def value():
        if avg_loss == 0:
            return 100.0
        return 100 - 100 / (1 + avg_gain / avg_loss)

    out[period] = value()
    for i in range(period + 1, len(closes)):
        change = closes[i] - closes[i - 1]
        avg_gain = (avg_gain * (period - 1) + max(change, 0)) / period
        avg_loss = (avg_loss * (period - 1) + max(-change, 0)) / period
        out[i] = value()
    return out


def get_rsi_data(ticker):
    result = {"ticker": ticker.upper(), "timeframes": {}}
    for name, (interval, rng) in TIMEFRAMES.items():
        meta, pairs = fetch_closes(ticker, interval, rng)
        result["name"] = meta.get("longName") or meta.get("shortName") or ticker.upper()
        result["price"] = meta.get("regularMarketPrice")
        result["currency"] = meta.get("currency", "")
        values = rsi([c for _, c in pairs])
        series = [[t, round(v, 2)] for (t, _), v in zip(pairs, values) if v is not None]
        result["timeframes"][name] = {"latest": series[-1][1] if series else None,
                                      "series": series[-100:]}
    return result


PAGE = r"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>RSI Viewer</title>
<style>
  body{font-family:system-ui,sans-serif;background:#f6f7f9;color:#1d2330;margin:0;padding:24px}
  .wrap{max-width:1000px;margin:auto}
  h1{margin:0 0 4px} p.sub{margin:0 0 20px;color:#5b6475}
  form{display:flex;gap:8px;margin-bottom:20px}
  input{font-size:18px;padding:10px 12px;border:1px solid #c9ced8;border-radius:8px;width:200px;text-transform:uppercase}
  button{font-size:16px;padding:10px 18px;border:0;border-radius:8px;background:#2f6fde;color:#fff;cursor:pointer}
  #status{color:#5b6475;margin-bottom:12px;min-height:1.2em}
  .grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:16px}
  .card{background:#fff;border-radius:12px;padding:16px;box-shadow:0 1px 3px rgba(0,0,0,.08)}
  .card h2{margin:0;font-size:15px;color:#5b6475;font-weight:600}
  .val{font-size:40px;font-weight:700;margin:4px 0}
  .tag{display:inline-block;padding:2px 10px;border-radius:99px;font-size:13px;font-weight:600}
  .over{background:#fde2e1;color:#b42318}.under{background:#dcfae6;color:#067647}.neutral{background:#eef0f4;color:#475467}
  svg{width:100%;height:140px;margin-top:10px}
  .note{margin-top:20px;font-size:13px;color:#5b6475}
</style></head><body><div class="wrap">
<h1>RSI Viewer</h1>
<p class="sub">Hourly, daily and weekly RSI (14 periods) for any ticker.</p>
<form id="f"><input id="t" placeholder="e.g. AAPL" value="AAPL" autofocus><button>Show RSI</button></form>
<div id="status"></div>
<div class="grid" id="grid"></div>
<p class="note">RSI above 70 is often read as "overbought", below 30 as "oversold".
Charts show the last 100 readings. Data from Yahoo Finance; may be delayed. Not financial advice.</p>
</div>
<script>
const grid = document.getElementById('grid'), status = document.getElementById('status');
function label(v){ return v>=70?['Overbought','over']:v<=30?['Oversold','under']:['Neutral','neutral']; }
function chart(series){
  const W=300,H=140,n=series.length; if(n<2) return '';
  const x=i=>i/(n-1)*W, y=v=>H-v/100*H;
  const pts=series.map((p,i)=>x(i).toFixed(1)+','+y(p[1]).toFixed(1)).join(' ');
  return `<svg viewBox="0 0 ${W} ${H}" preserveAspectRatio="none">
    <rect x="0" y="${y(70)}" width="${W}" height="${y(30)-y(70)}" fill="#eef3fd"/>
    <line x1="0" x2="${W}" y1="${y(70)}" y2="${y(70)}" stroke="#d92d20" stroke-dasharray="4 3" stroke-width="1"/>
    <line x1="0" x2="${W}" y1="${y(30)}" y2="${y(30)}" stroke="#079455" stroke-dasharray="4 3" stroke-width="1"/>
    <polyline points="${pts}" fill="none" stroke="#2f6fde" stroke-width="2" vector-effect="non-scaling-stroke"/></svg>`;
}
async function load(t){
  status.textContent='Loading '+t+'…'; grid.innerHTML='';
  try{
    const r=await fetch('/api/rsi?ticker='+encodeURIComponent(t)); const d=await r.json();
    if(!r.ok) throw new Error(d.error||'Request failed');
    status.textContent=`${d.name} (${d.ticker}) — last price ${d.price} ${d.currency}`;
    for(const [name,tf] of Object.entries(d.timeframes)){
      const v=tf.latest, [txt,cls]=v==null?['Not enough data','neutral']:label(v);
      grid.insertAdjacentHTML('beforeend',`<div class="card"><h2>${name[0].toUpperCase()+name.slice(1)} RSI</h2>
        <div class="val">${v==null?'—':v.toFixed(1)}</div><span class="tag ${cls}">${txt}</span>${chart(tf.series)}</div>`);
    }
  }catch(e){ status.textContent='Error: '+e.message; }
}
document.getElementById('f').onsubmit=e=>{e.preventDefault(); const t=document.getElementById('t').value.trim(); if(t) load(t);};
load('AAPL');
</script></body></html>"""


class Handler(BaseHTTPRequestHandler):
    def send(self, code, body, ctype):
        data = body.encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        url = urllib.parse.urlparse(self.path)
        if url.path == "/":
            return self.send(200, PAGE, "text/html; charset=utf-8")
        if url.path == "/api/rsi":
            ticker = urllib.parse.parse_qs(url.query).get("ticker", [""])[0].strip()
            if not ticker:
                return self.send(400, json.dumps({"error": "Enter a ticker"}), "application/json")
            try:
                return self.send(200, json.dumps(get_rsi_data(ticker)), "application/json")
            except Exception as e:
                msg = "Ticker not found" if "404" in str(e) else str(e)
                return self.send(404, json.dumps({"error": msg}), "application/json")
        self.send(404, "Not found", "text/plain")

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    print(f"RSI Viewer running at http://localhost:{port}  (Ctrl+C to stop)")
    ThreadingHTTPServer(("", port), Handler).serve_forever()
