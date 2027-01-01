"""A researcher's page of claim cards: one offline HTML file with every card, filters by confidence and place, a
search box, each card's sources, figure history and links, and a notes box per card kept in the browser."""

from __future__ import annotations

import html
import json
from typing import Dict, List

COL = {"confirmed": "#5BAE5B", "corroborated": "#5BAE5B", "reported": "#F2B705", "single source": "#F2B705",
       "unverified": "#F2B705", "disputed": "#D62828"}


def research_page(cards: List[Dict], title: str = "Claims for review") -> str:
    places = sorted({c.get("where") or "" for c in cards} - {""})
    levels = sorted({c.get("confidence") or "" for c in cards} - {""})
    items = []
    for i, c in enumerate(cards):
        hist = "".join(f"<li>{html.escape(str(h.get('date', '')))}: {html.escape(str(h.get('number', '')))} "
                       f"({html.escape(str(h.get('source', '')))})</li>" for h in c.get("figure_history", []))
        links = " ".join(f'<a href="{html.escape(u)}" target="_blank" rel="noopener">{j + 1}</a>'
                         for j, u in enumerate(c.get("links", [])) if str(u).startswith("http"))
        contra = "".join(f"<li>{html.escape(x)}</li>" for x in c.get("contradictions", []))
        fr = c.get("first_reported") or {}
        items.append(
            f"<div class='c' data-conf='{html.escape(c.get('confidence', ''))}' data-where='{html.escape(c.get('where') or '')}'"
            f" style='border-left-color:{COL.get(c.get('confidence', ''), '#1F5AA6')}'>"
            f"<b>{html.escape(c.get('confidence', ''))}</b> · {html.escape(c.get('where') or '')} · "
            f"{c.get('independent_sources', len(c.get('sources', [])))} independent source(s)"
            f"<p>{html.escape(c.get('claim', ''))}</p>"
            f"<div class='s'>First: {html.escape(str(fr.get('date', '')))} {html.escape(str(fr.get('source', '')))}"
            f" · Sources: {html.escape(', '.join(c.get('sources', [])))} · Links: {links or '-'}</div>"
            + (f"<ul class='s'>{hist}</ul>" if hist else "") + (f"<ul class='x'>{contra}</ul>" if contra else "")
            + f"<textarea data-k='{i}' placeholder='Your notes (kept in this browser)'></textarea></div>")
    opt = lambda xs: "".join(f"<option>{html.escape(x)}</option>" for x in xs)  # noqa: E731
    return f"""<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(title)}</title><style>body{{font-family:system-ui,sans-serif;margin:0;font-size:16px}}
main{{max-width:980px;margin:auto;padding:14px}}h1{{color:#1F5AA6}}.bar{{display:flex;gap:8px;flex-wrap:wrap}}
.bar *{{font-size:15px;padding:8px}}.c{{background:#f7f8fb;border-left:8px solid #1F5AA6;border-radius:10px;padding:12px;
margin:10px 0}}.s{{color:#555;font-size:14px}}.x{{color:#D62828;font-size:14px}}textarea{{width:100%;min-height:50px;
margin-top:6px}}</style></head><body><main><h1>{html.escape(title)}</h1><div class="bar">
<input id="q" placeholder="Search" oninput="f()"><select id="cf" onchange="f()"><option value="">all confidence</option>{opt(levels)}</select>
<select id="wh" onchange="f()"><option value="">all places</option>{opt(places)}</select><span id="n" class="s"></span></div>
{''.join(items)}<p class="s">A research aid: every claim needs checking against its sources before it is used.</p>
</main><script>const K='claim-notes';let N={{}};try{{N=JSON.parse(localStorage.getItem(K)||'{{}}')}}catch(e){{}}
document.querySelectorAll('textarea').forEach(t=>{{t.value=N[t.dataset.k]||'';t.oninput=()=>{{N[t.dataset.k]=t.value;
try{{localStorage.setItem(K,JSON.stringify(N))}}catch(e){{}}}}}});
function f(){{const q=document.getElementById('q').value.toLowerCase(),c=document.getElementById('cf').value,
w=document.getElementById('wh').value;let n=0;document.querySelectorAll('.c').forEach(e=>{{const ok=(!c||e.dataset.conf===c)&&
(!w||e.dataset.where===w)&&e.innerText.toLowerCase().includes(q);e.style.display=ok?'':'none';n+=ok}});
document.getElementById('n').textContent=n+' of {len(cards)} claims'}}f();
const _data={json.dumps(len(cards))};</script></body></html>"""
