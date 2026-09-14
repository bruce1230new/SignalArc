"""Tiny dependency-free web server for the SignalArc ticker demo."""

from __future__ import annotations

import argparse
import asyncio
import json
import os
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from signalarc.analysis.service import AnalysisValidationError, analyze_package

from .market_data import MarketDataError, build_evidence_package


def _page() -> str:
    return """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>SignalArc · Stock entry screen</title>
<style>
:root{color-scheme:dark;--bg:#07100d;--panel:#101b17;--line:#283a32;--ink:#edf5f0;--muted:#91a59a;--lime:#b9f44b;--red:#ff7b75;--amber:#ffc65b}*{box-sizing:border-box}body{margin:0;background:radial-gradient(circle at 50% -20%,#203b2e 0,var(--bg) 48%);color:var(--ink);font:15px/1.55 ui-sans-serif,system-ui,-apple-system,sans-serif;min-height:100vh}.wrap{max-width:980px;margin:auto;padding:64px 24px}.eyebrow{color:var(--lime);font:700 12px/1.2 ui-monospace,monospace;letter-spacing:.18em;text-transform:uppercase}h1{font-size:clamp(38px,7vw,72px);line-height:1.02;letter-spacing:-.055em;margin:18px 0;max-width:780px}.sub{color:var(--muted);font-size:18px;max-width:640px}.search{display:flex;gap:10px;margin:38px 0 18px;max-width:620px}.search input{flex:1;background:#0b1511;border:1px solid var(--line);border-radius:12px;padding:16px 18px;color:var(--ink);font:700 18px ui-monospace,monospace;text-transform:uppercase;outline:none}.search input:focus{border-color:var(--lime);box-shadow:0 0 0 3px #b9f44b18}.search button{background:var(--lime);border:0;border-radius:12px;padding:0 24px;color:#10180f;font-weight:800;cursor:pointer}.search button:disabled{opacity:.5;cursor:wait}.note{color:var(--muted);font-size:12px}.result{display:none;margin-top:42px}.top{display:grid;grid-template-columns:1fr auto;gap:20px;align-items:start;border-top:1px solid var(--line);padding-top:30px}.symbol{font:800 40px ui-monospace,monospace}.price{font-size:18px;color:var(--muted)}.verdict{text-align:right}.badge{display:inline-block;border:1px solid var(--line);border-radius:999px;padding:8px 13px;font:800 13px ui-monospace,monospace;letter-spacing:.08em}.RESEARCH{color:var(--lime);border-color:#b9f44b66;background:#b9f44b12}.WATCH{color:var(--amber);border-color:#ffc65b66;background:#ffc65b12}.AVOID{color:var(--red);border-color:#ff7b7566;background:#ff7b7512}.confidence{color:var(--muted);margin-top:7px}.summary{font-size:24px;line-height:1.35;letter-spacing:-.02em;margin:30px 0}.grid{display:grid;grid-template-columns:repeat(2,1fr);gap:14px}.card{background:linear-gradient(145deg,#13221b,#0e1814);border:1px solid var(--line);border-radius:16px;padding:22px}.card h2{font-size:12px;letter-spacing:.13em;text-transform:uppercase;color:var(--muted);margin:0 0 14px}.card ul{padding-left:19px;margin:0}.card li+li{margin-top:9px}.process{margin:0 0 14px}.step{display:grid;grid-template-columns:28px 1fr;gap:12px;position:relative;padding:0 0 18px}.step:last-child{padding-bottom:0}.step:not(:last-child):after{content:'';position:absolute;left:13px;top:27px;bottom:2px;width:1px;background:var(--line)}.step-number{display:grid;place-items:center;width:28px;height:28px;border-radius:50%;background:#b9f44b18;border:1px solid #b9f44b55;color:var(--lime);font:700 11px ui-monospace,monospace}.step-type{display:inline-block;color:var(--muted);font:700 10px ui-monospace,monospace;letter-spacing:.08em;text-transform:uppercase;margin-bottom:3px}.claims{margin-top:14px}.claim{border-left:2px solid var(--line);padding:7px 12px;margin:8px 0}.claim span{font:700 10px ui-monospace,monospace;color:var(--muted);text-transform:uppercase}.error{display:none;color:#ffd0cd;border:1px solid #ff7b7544;background:#ff7b7510;border-radius:12px;padding:14px 16px;margin-top:20px}.loading{display:none;color:var(--lime);margin-top:20px;font-family:ui-monospace,monospace}.loading-detail{display:block;color:var(--muted);font:12px ui-sans-serif,system-ui;margin-top:5px}@media(max-width:680px){.wrap{padding-top:38px}.grid{grid-template-columns:1fr}.search{flex-direction:column}.search button{height:52px}.top{grid-template-columns:1fr}.verdict{text-align:left}}
</style></head><body><main class="wrap"><div class="eyebrow">SignalArc / quick screen</div><h1>Is this a sensible entry—or a trap?</h1><p class="sub">Enter a US ticker. SignalArc calculates its price, trend, volume, liquidity, and risk context, then asks an LLM for a grounded decision.</p><form class="search" id="form"><input id="symbol" maxlength="10" placeholder="AAPL" value="AAPL" aria-label="Stock ticker"><button id="go">Analyze stock</button></form><p class="note">Research demo only · Daily market data · No live news, fundamentals, or personalized advice</p><div class="loading" id="loading"><span id="loading-stage">LOADING MARKET DATA…</span><span class="loading-detail">The detailed rationale will appear with the result.</span></div><div class="error" id="error"></div><section class="result" id="result"><div class="top"><div><div class="symbol" id="ticker"></div><div class="price" id="price"></div></div><div class="verdict"><div class="badge" id="badge"></div><div class="confidence" id="confidence"></div></div></div><div class="summary" id="summary"></div><article class="card process"><h2>How SignalArc reached this decision</h2><div id="process"></div></article><div class="grid"><article class="card"><h2>Why it could work</h2><ul id="upside"></ul></article><article class="card"><h2>What could go wrong</h2><ul id="downside"></ul></article><article class="card"><h2>Wait for this</h2><ul id="confirm"></ul></article><article class="card"><h2>Thesis breaks if</h2><ul id="invalidate"></ul></article></div><article class="card claims"><h2>Evidence & interpretation</h2><div id="claims"></div></article></section></main>
<script>
const $=id=>document.getElementById(id), list=(id,x)=>$(id).innerHTML=(x?.length?x:['Not enough evidence']).map(v=>`<li>${esc(v)}</li>`).join(''), esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
$('form').addEventListener('submit',async e=>{e.preventDefault();$('error').style.display='none';$('result').style.display='none';$('loading').style.display='block';$('go').disabled=true;const stages=['LOADING MARKET DATA…','CALCULATING TREND & RISK SIGNALS…','ASKING THE LLM TO WEIGH THE EVIDENCE…','VALIDATING THE DECISION…'];let stage=0;$('loading-stage').textContent=stages[0];const timer=setInterval(()=>{$('loading-stage').textContent=stages[Math.min(++stage,stages.length-1)]},1800);try{const r=await fetch('/api/analyze',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({symbol:$('symbol').value})});const d=await r.json();if(!r.ok)throw Error(d.error||'Analysis failed');const a=d.analysis,m=d.market;$('ticker').textContent=a.symbol;$('price').textContent=`${m.currency} ${Number(m.price).toFixed(2)} · ${m.exchange}`;$('badge').textContent=a.verdict==='RESEARCH'?'RESEARCH FURTHER':a.verdict==='WATCH'?'WAIT / WATCH':'AVOID FOR NOW';$('badge').className='badge '+a.verdict;$('confidence').textContent=`${Math.round(a.confidence*100)}% confidence`;$('summary').textContent=a.catalyst.summary;$('process').innerHTML=a.decision_process.map((s,i)=>`<div class="step"><div class="step-number">${i+1}</div><div><span class="step-type">${esc(s.claim_type)} · evidence ${s.evidence_ids.length?s.evidence_ids.map(esc).join(', '):'not required'}</span><div>${esc(s.text)}</div></div></div>`).join('');list('upside',a.continuation_case);list('downside',a.reversal_case);list('confirm',a.confirmation_signals);list('invalidate',a.invalidation_signals);$('claims').innerHTML=a.claims.map(c=>`<div class="claim"><span>${esc(c.claim_type)}</span><div>${esc(c.text)}</div></div>`).join('');$('result').style.display='block'}catch(err){$('error').textContent=err.message;$('error').style.display='block'}finally{clearInterval(timer);$('loading').style.display='none';$('go').disabled=false}});
</script></body></html>"""


class DemoHandler(BaseHTTPRequestHandler):
    def _send(self, status: HTTPStatus, body: bytes, content_type: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:  # noqa: N802
        if self.path != "/":
            self._send(HTTPStatus.NOT_FOUND, b"Not found", "text/plain; charset=utf-8")
            return
        self._send(HTTPStatus.OK, _page().encode(), "text/html; charset=utf-8")

    def do_POST(self) -> None:  # noqa: N802
        if self.path != "/api/analyze":
            self._send(HTTPStatus.NOT_FOUND, b"Not found", "text/plain; charset=utf-8")
            return
        try:
            length = min(int(self.headers.get("Content-Length", "0")), 4096)
            payload = json.loads(self.rfile.read(length))
            package = build_evidence_package(str(payload.get("symbol", "")))
            record = asyncio.run(analyze_package(package, tracing_disabled=True))
            market = json.loads(package.evidence[0].summary.split(": ", 1)[1].split(". This demo", 1)[0])
            response = json.dumps({"analysis": record.analysis.model_dump(mode="json"), "market": market}).encode()
            self._send(HTTPStatus.OK, response, "application/json")
        except (MarketDataError, AnalysisValidationError, json.JSONDecodeError, ValueError) as exc:
            response = json.dumps({"error": str(exc)}).encode()
            self._send(HTTPStatus.BAD_REQUEST, response, "application/json")
        except Exception as exc:  # keep internal details out of the browser
            message = "Analysis service failed. Check OPENAI_API_KEY and try again."
            if os.getenv("SIGNALARC_DEBUG") == "1":
                message = f"{message} ({type(exc).__name__}: {exc})"
            self._send(HTTPStatus.INTERNAL_SERVER_ERROR, json.dumps({"error": message}).encode(), "application/json")

    def log_message(self, format: str, *args: object) -> None:
        print(f"[SignalArc] {format % args}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the SignalArc ticker-analysis demo.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", default=8000, type=int)
    args = parser.parse_args()
    server = ThreadingHTTPServer((args.host, args.port), DemoHandler)
    print(f"SignalArc demo running at http://{args.host}:{args.port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
