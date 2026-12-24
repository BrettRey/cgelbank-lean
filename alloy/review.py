"""Make a local review page beside corpus.json, with optional full-tree pairs."""
from collections import Counter
from html import escape
import json
from pathlib import Path
import sys


def page(data, folder):
    rows = data["edits"]
    seeds = data["seeds"]
    counts = data["counts"]
    silent = [(i,e) for i,e in enumerate(rows) if e["result"]!="allowed" and e["validator"]=="clean"]
    out = ['''<!doctype html><meta charset=utf-8><title>CGELBank revision replay</title>
<style>body{max-width:68rem;margin:3em auto;font:16px/1.55 system-ui;color:#183448}
h1,h2{font-family:Georgia}table{width:100%;border-collapse:collapse}
td,th{text-align:left;border-bottom:1px solid #ddd;padding:5px}summary{cursor:pointer}
details{padding:.5em;border-top:1px solid #ccd}a{color:#086355}p{max-width:75ch}
input{font:inherit;padding:.45em;width:90%}</style><h1>Changes to CGELBank annotations</h1>''',
           f'<p>From {counts["sentences"]} source sentences, {len(seeds)} qualifying subtrees '
           f'of up to {data["limit"]} nodes gave {len(rows)} single-function edits. '
           'Subtrees overlap. The full sentence is checked in Python. Each local Alloy test '
           'omits context above its root.</p><h2>Proposed changes</h2>'
           '<p>Each replacement is applied independently. Counts of lost or gained edits '
           'compare the two rules on the same generated edits. Source losses count occurrences.</p>']
    for key,new in data["changes"].items():
        lost = [s for s in seeds if key in s["lost"]]
        drops = sum(e["result"]=="allowed" and key not in e["revised"] for e in rows)
        gains = sum(e["result"]!="allowed" and key in e["revised"] for e in rows)
        out.append(f'<details><summary>{escape(key)} → {escape(new)} · {len(lost)} source losses · '
                   f'{drops} edits lost · {gains} gained</summary>')
        for s in lost:
            out.append(f'<div>{escape(s["file"])} · {escape(s["sentence"] or "")} · root {s["parent"]}</div>')
        out.append('</details>')
    out.append('<h2>Validator replay</h2><table><tr><th>Alloy result</th><th>Python silent</th>'
               '<th>Notice or assertion</th></tr>')
    tally = Counter((e["result"],e["validator"]=="clean") for e in rows)
    for k in sorted({k for k,_ in tally}):
        out.append(f'<tr><td>{escape(k)}</td><td>{tally[k,True]}</td><td>{tally[k,False]}</td></tr>')
    out.append(f'''</table><h2>{len(silent)} edits to examine</h2>
<p>These generated changes fail a modeled condition and draw no Python notices.
The source sentences are unchanged. A disagreement can reflect an assumption in
the model, a context restriction, or a gap in validation.</p>
<input type=search aria-label="Filter edits" placeholder="Filter by sentence, role, or rule"
oninput="for(const r of document.querySelectorAll('tbody#edits tr')) r.hidden=!r.textContent.toLowerCase().includes(this.value.toLowerCase())">
<table><thead><tr><th>Sentence</th><th>Parent → child</th><th>Function change</th>
<th>Rule</th><th>Files</th></tr></thead><tbody id=edits>''')
    for i,e in silent:
        prefix = f"pairs/{i:05d}-{e['result']}"
        links = " ".join(f'<a href="{prefix}-{tag}.cgel">{tag}</a>' for tag in ("source","edited")
                         if (folder/f"{prefix}-{tag}.cgel").is_file())
        out.append(f'<tr><td>{escape(e["sentence"] or "")} · {e["node"]}</td>'
                   f'<td>{escape(e["category"])} → {escape(e["child"])}</td>'
                   f'<td>{escape(e["old"])} → {escape(e["new"])}</td>'
                   f'<td>{escape(e["result"])}</td><td>{links}</td></tr>')
    out.append('</tbody></table><p><a href="corpus.json">Full local results</a></p>')
    return "\n".join(out)


if __name__ == "__main__":
    path = Path(sys.argv[1])
    path.with_name("index.html").write_text(page(json.loads(path.read_text()), path.parent))
