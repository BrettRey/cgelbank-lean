"""Summarize timed searches and show each index on its anchor and gaps."""
from html import escape
import json
from pathlib import Path
import sys


def tree_text(witness):
    tree = witness["tree"]
    links = dict(witness["links"])
    marks = {a:f"x{i}" for i,a in enumerate(sorted(set(links.values())),1)}

    def visit(i,level):
        cat, role, _, host = tree[i]
        label = marks.get(links.get(i,i))
        extra = f"  (second parent {host})" if host >= 0 else ""
        yield "  "*level + f"{i} " + (role+" " if role else "") + cat + (
            f" [{label}]" if label else "") + extra
        for j,(_,_,p,_) in enumerate(tree):
            if p == i:
                yield from visit(j,level+1)
    return "\n".join(visit(0,0))


def report(folder):
    table = ["model\tquery\tnodes\tstatus\tseconds\tlimit_seconds\tsolver\tmodel_sha256"]
    html = ['''<!doctype html><meta charset=utf-8><title>CGELBank · Larger scopes</title>
<style>body{font:16px/1.5 system-ui;margin:4vw auto;max-width:66rem;padding:1em;color:#183446}
h1,h2{font-family:Georgia}td,th{padding:.45em;text-align:left;border-bottom:1px solid #ddd}
details{border-top:1px solid #ccd;padding:.65em}summary{cursor:pointer}pre{background:#f1f5f6;padding:1em;overflow:auto}
div{overflow:auto}small{color:#4a6174}a{color:#086355}b{color:#994215}</style>
<h1>CGELBank · Larger scopes</h1>
<p>Times in seconds, including startup. Empty means no witness at that exact size.
A timeout leaves the question open. A dash means the query was skipped.
<a href="timings.tsv">All results</a></p>''']
    for group,title in [("baseline","Original queries"),("paths","Nominal paths only"),
                        ("links","Multiple dependencies and controls")]:
        rows = {}
        for path in sorted((folder/group).glob("*.json")):
            r = json.loads(path.read_text())
            k,n = r["name"], r["nodes"]
            rows.setdefault(k,{})[n] = r
            table.append("\t".join(map(str,[group,k,n,r["status"],r["seconds"],r["timeout"],
                                              r["solver"],r["model"]])))
        html.append(f"<h2>{title}</h2>")
        if group == "links":
            html.append('''<p>Equal indices identify the anchor and its gaps.
Swapped, crossed and wrongClause deliberately omit one requirement.
The combinedFixed, objectsFixed, copula, swapped, twins and crossed tests fix the primary tree.</p>''')
            for k, entries in rows.items():
                for n,r in entries.items():
                    text = tree_text(r["witnesses"][0]) if r["status"]=="sat" else "No conclusion"
                    html.append(f'<details><summary>{escape(k)} · {n} nodes · {r["status"]} · '
                                f'{r["seconds"]} s</summary><pre>{escape(text)}</pre></details>')
            continue
        html.append("<div><table><tr><th>Question</th>"+"".join(f"<th>{n}</th>" for n in range(13,21))+"</tr>")
        for k,entries in rows.items():
            html.append(f"<tr><td>{escape(k)}</td>")
            for n in range(13,21):
                r = entries.get(n)
                if r is None:
                    html.append("<td>—</td>")
                    continue
                status = {"sat":"found","timeout":"<b>timeout</b>","unsat":"empty"}[r["status"]]
                html.append(f'<td>{status}<br><small>{r["seconds"]:.2f}</small></td>')
            html.append("</tr>")
        html.append("</table></div>")
    (folder/"timings.tsv").write_text("\n".join(table)+"\n")
    (folder/"index.html").write_text("\n".join(html)+"\n")


if __name__ == "__main__":
    report(Path(sys.argv[1]))
