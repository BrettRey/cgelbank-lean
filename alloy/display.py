"""Self-contained comparison view for the generated examples."""
from html import escape

NOTES = {
    "subject": ("Coordinator as subject", "Require a projected NP subject in this clause fragment."),
    "stranding": ("Stranded to", "Allow higher Head VPs above the two VPs that share to."),
    "dependency": ("One gap, two descriptions", "Make preposing exclude auxiliary inversion. The example loses one description and keeps its auxiliary analysis."),
    "fusion": ("Restoring a modifier branch", "Compare grandparent attachment with expanded binary branching. The control has an ordinary modifier and a fused head and satisfies both interpretations."),
    "ordering": ("Position of a fused head", "Add the reference validator’s first-daughter condition to the expanded binary test."),
    "collision": ("Loss of a nominal label", "Look for two distinct source labelings of one tree that become identical under §5.1. Then require the reference categories. The control allows the two labelings to agree."),
    "projection": ("VP layers", "Apply §3.1.4(2) only to unary projections. A verb with an object can then sit under a modified VP."),
    "paths": ("Double-complement PP", "Allow the third daughter in §3.1.3 (15) despite the binary limit in §3.1.4(6)."),
    "objects": ("Double objects", "Keep both objects on the same VP level when no modifier intervenes."),
    "supplements": ("Supplements", "Exclude supplements when counting daughters for binary branching."),
    "inversion": ("Inverted auxiliary", "Require bare V_aux in Prenucleus in this question frame."),
    "indexing": ("Competing anchors", "Require a unique overt bearer of the gap index. The subject is the only possible competitor here."),
    "verbs": ("Coordinated verbs", "Require a phrase even for the unmarked first coordinate of §5.2.2."),
    "numerals": ("Additive numerals", "Exclude a split of a basic numeral below 100. Keep an additive unit after a magnitude."),
    "custom": ("Custom revision", "The control tests the new predicate without the optional filter."),
}


def page(report):
    limit = report["limit"]
    rows = ['''<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>CGELBank · Revision comparisons</title>
<style>
body{font:17px/1.5 system-ui;color:#182f39;background:#f7f6f2;max-width:980px;margin:auto;padding:3vw}
h1,h2{font-family:Georgia,serif;line-height:1.2}h1{font-size:2.4em}
h2{margin-top:1.6em}p{max-width:74ch}small,code{overflow-wrap:anywhere;color:#485969}
details{background:white;border-top:1px solid #d9dfe1;padding:12px}
summary{cursor:pointer}summary span{float:right;color:#086355;font-weight:600}
pre{overflow:auto;font-size:14px;background:#f0f4f5;padding:14px}a{color:#095c62}
strong{color:#924013}nav a{margin-right:1em;display:inline-block}footer{margin-top:2em}
</style><h1>What changes under a new rule?</h1>''',
            f"<p>Alloy searched every exact size from 1 to {limit} nodes. Expand a result to see one smallest example and the other sizes with solutions. The words illustrate the structures after solving.</p>",
            "<p>These are constructed trees. An empty result applies only to this fragment and bound. Controls check that the background rules admit a tree.</p>"]
    groups = list(dict.fromkeys(k.split("_")[0] for k in report["results"]))
    rows.append("<nav>" + "".join(f'<a href="#{k}">{NOTES[k][0]}</a>' for k in groups) + "</nav>")
    for key in groups:
        title, note = NOTES[key]
        rows.append(f'<h2 id="{key}">{title}</h2><p>{note}</p>')
        for direction, label in [("removed","Only before"), ("added","Only after"), ("control","Control")]:
            name = key+"_"+direction
            result = report["results"][name]
            sizes = result["sizes"]
            amount = f"{sizes[0]} nodes" if sizes else "None in scope"
            if not sizes and direction == "control":
                amount = "<strong>No control in scope</strong>"
            rows.append(f'<details><summary><span>{amount}</span>{label}</summary>')
            rows.append(f'<code>{escape(result["predicate"])}</code>')
            if sizes:
                rows.append("<p>Sizes with solutions · "+", ".join(map(str,sizes))+"</p>")
            for tag, tree in result["trees"].items():
                words = tree.splitlines()[2].removeprefix("# text = ")
                rows.append(f'<a href="{name}-{tag}.cgel">{tag} · {escape(words)}</a>')
                rows.append("<pre>"+escape(tree.split("\n",4)[4].rstrip())+"</pre>")
            rows.append("</details>")
    if "structures_sha256" in report:
        rows.append(f'<p><small>Structures SHA-256 {report["structures_sha256"]}</small></p>')
    rows.append(f'<footer><small>Alloy 6.2.0 · <a href="report.json">JSON</a> · Model SHA-256 {report["model_sha256"]}</small></footer></html>')
    return "\n".join(rows)
