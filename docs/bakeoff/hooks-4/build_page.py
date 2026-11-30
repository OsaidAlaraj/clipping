"""Builds blind.html: per segment the owner picks the best line without seeing which variant wrote it. Same line from two variants is shown once.
The key (which variant wrote which line) is hidden until Finish. Based on the proven hooks-3 page: note the escaped newline `\\n` inside the Python string."""
import base64
import json
import random
from pathlib import Path

HERE = Path(__file__).parent
seg = json.loads((HERE / "segments.json").read_text(encoding="utf-8"))["segments"]
res = json.loads((HERE / "results.json").read_text(encoding="utf-8"))
rng = random.Random(11)
cards, key = [], {}
for s in seg:
    lines = {}
    for r in res:
        if r["segment"] == s["id"] and r["sample"] == 0 and r["hook"]:
            lines.setdefault(r["hook"], []).append(r["variant"])
    items = list(lines.items())
    rng.shuffle(items)
    key[s["id"]] = [v for _, v in items]
    cards.append({"id": s["id"], "text": s["text"], "lang": s["lang"], "options": [h for h, _ in items]})
k = base64.b64encode(json.dumps(key).encode()).decode()
html = """<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>Hooks blind pick 4</title>
<style>body{font:16px system-ui;max-width:720px;margin:0 auto;padding:16px;background:#111;color:#eee}.c{border:1px solid #333;border-radius:12px;padding:14px;margin:14px 0}
label{display:block;padding:10px;border-radius:8px;margin:6px 0;background:#1c1c1c;cursor:pointer}input:checked+span{font-weight:700;color:#7fdc9a}details{color:#999;font-size:14px}button{padding:10px 16px;border-radius:8px;border:0;background:#7fdc9a;margin:6px 6px 0 0}pre{white-space:pre-wrap}</style>
<h1>Pick the better line per clip</h1><p>Variants are hidden. Same line from two variants is shown once. Choose "none" if all are bad. A good line is a short headline about the story, not a quote of the speaker.</p><div id=app></div>
<button onclick=fin()>Finish and reveal</button><pre id=out></pre>
<script>const D=__D__,K="__K__",S=JSON.parse(localStorage.getItem('h4')||'{}');
const app=document.getElementById('app');D.forEach((c,i)=>{const d=document.createElement('div');d.className='c';const rtl=c.lang=='ar'?' dir=rtl':'';d.innerHTML='<b>Clip '+(i+1)+' ('+c.lang+')</b><details><summary>What is said</summary><div'+rtl+'>'+c.text+'</div></details>'+c.options.concat(['none']).map((o,j)=>'<label'+rtl+'><input type=radio name=s'+i+' value='+j+(S[c.id]==j?' checked':'')+'> <span>'+o.replace(/</g,'&lt;')+'</span></label>').join('');
d.onchange=e=>{S[c.id]=+e.target.value;localStorage.setItem('h4',JSON.stringify(S))};app.appendChild(d)});
function fin(){const k=JSON.parse(atob(K));const t={};D.forEach(c=>{const j=S[c.id];if(j===undefined)return;const v=j<c.options.length?k[c.id][j].join('+'):'none';t[v]=(t[v]||0)+1});
document.getElementById('out').textContent='Picks per variant: '+JSON.stringify(t,null,1)+'\\nAnswers: '+JSON.stringify(S)}</script>"""
(HERE / "blind.html").write_text(html.replace("__D__", json.dumps(cards, ensure_ascii=False)).replace("__K__", k), encoding="utf-8")
print("blind.html:", len(cards), "clips,", sum(len(c["options"]) for c in cards), "lines")
