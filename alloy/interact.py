"""Bounded tests on one compositional model of CGELBank primary trees."""
import argparse
from hashlib import sha256
from html import escape
import json
from pathlib import Path
import re
import subprocess
import tempfile
import xml.etree.ElementTree as ET

from compare import HERE, SHA, alloy

MODEL = HERE / "shared.als"
RULES = "headed projection valency coordinates fusion precedence layers branching vpLevels objects dependency".split()
FEATURES = {
    "coord": "some coord",
    "det": "some role.RDet_Head",
    "mod": "some role.RMod_Head",
    "gap": "some kind.KGAP",
    "supp": "some role.RSupplement",
    "extra": "some role.RExtraposedObj",
    "objects": "some role.RObj_dir",
    "doublePP": "some p: Node | doublePP[p]",
}
CHANGES = {"branching": "strictBinary", "layers": "literalLayers", "precedence": "allowLateFusion"}


def role_name(atom):
    return atom.split("$")[0][1:].replace("_Head", "-Head")


def read_tree(path, suffix=""):
    instance = ET.parse(path).getroot().find("instance")

    def pairs(key):
        field = instance.find(f"field[@label='{key}']")
        return {row[-2].get("label"): row[-1].get("label") for row in field.findall("tuple")}

    nodes = [next(iter(pairs("First").values()))]
    nxt = pairs("Next")
    while nodes[-1] in nxt:
        nodes.append(nxt[nodes[-1]])
    kind, role, up, host = map(pairs, ("kind", "role"+suffix, "up", "host"+suffix))
    assert set(nodes) == set(kind)
    return [(kind[n].split("$")[0][1:], role_name(role.get(n, "R")),
             nodes.index(up[n]) if n in up else -1, nodes.index(host[n]) if n in host else -1)
            for n in nodes]


def solve(model, commands, repeat=1, decode=read_tree, *, solver="sat4j", timeout=420):
    """Commands map query names to (size, expression). Check the entire receipt."""
    with tempfile.TemporaryDirectory() as tmp:
        src, out = Path(tmp)/"shared.als", Path(tmp)/"results"
        src.write_text(model + "\n" + "\n".join(
            f"{name}: run {{ {expr} }} for exactly {n} Node" for name,(n,expr) in commands.items()))
        subprocess.run(["java", "-Xmx1500m", "-jar", str(alloy()), "exec", "-q", "-t", "xml",
                        "-s", solver, "-c", "*", "-r", str(repeat), "-o", str(out), str(src)], check=True, timeout=timeout)
        receipt = json.loads((out/"receipt.json").read_text())["commands"]
        if set(receipt) != set(commands):
            raise RuntimeError("missing or unexpected commands")
        for name, (n, _) in commands.items():
            files = sorted(out.glob(f"{name}-solution-*.xml"))
            row = receipt[name]
            if row["scopes"] != [f"exactly {n} Node"] or len(row.get("solution", [])) != len(files):
                raise RuntimeError(f"incomplete solver output for {name}")
            trees = [decode(path) for path in files]
            if decode is read_tree and any(len(t) != n for t in trees):
                raise RuntimeError("incorrect tree size")
            yield name, trees


def holds(except_for=()):
    return " and ".join(r for r in RULES if r not in except_for)


def queries(changes):
    base = holds()
    checks = {"common": base}
    for r in RULES:
        checks["omit_"+r] = f"{holds([r])} and not {r}"
    for name, expr in FEATURES.items():
        checks["control_"+name] = f"{base} and ({expr})"
    for r, new in changes.items():
        if r not in RULES or not re.fullmatch("[A-Za-z][A-Za-z0-9_]*", new):
            raise ValueError("expected a rule name and replacement predicate")
        revised = holds([r]) + " and " + new
        checks["before_"+r] = base + " and not " + new
        checks["after_"+r] = revised + " and not " + r
        checks["revised_"+r] = revised
    checks["late_supplement"] = holds(["precedence"]) + " and firstCore and not precedence"
    checks["late_integrated"] = holds(["precedence"]) + " and allowLateFusion and not firstCore"
    for pair in ("coord det", "coord mod", "gap supp", "extra supp", "objects coord",
                 "doublePP supp", "mod supp", "det supp", "objects supp"):
        a,b = pair.split()
        checks["mix_"+a+"_"+b] = f"{base} and ({FEATURES[a]}) and ({FEATURES[b]})"
    # Require direct interaction as well as co-occurrence somewhere.
    for name, expr in {
        "coordinatedNP": "some n: role.RDet_Head | n.host.role = RCoordinate",
        "supplementOnHost": "some n: fused | some (kids[n.host] & role.RSupplement)",
        "supplementOnPP": "some p: Node | doublePP[p] and some (kids[p] & role.RSupplement)",
        "coordinatedObject": "some (coord & role.RObj_dir)",
        "supplementOnExtra": "some n: role.RExtraposedObj | some (kids[n.up] & role.RSupplement)",
        "supplementOnGap": "some n: kind.KGAP | some (kids[n.up] & role.RSupplement)",
    }.items():
        checks["joint_"+name] = base + " and (" + expr + ")"
    return checks


def render(tree):
    def visit(i, indent):
        cat, role, _, host = tree[i]
        prefix = f":{role} " if role else ""
        if cat == "GAP" or role == "Prenucleus":
            prefix += "x / "
        suffix = f"  [second parent {host}]" if host >= 0 else ""
        yield "  "*indent + f"{i} {prefix}{cat}{suffix}"
        for j, (_, _, parent, _) in enumerate(tree):
            if parent == i:
                yield from visit(j, indent+1)
    return "\n".join(visit(0, 0))


def run(model, changes, limit, out):
    checks = queries(changes)
    rows = {k: dict(predicate=v, through=0, tree=None) for k,v in checks.items()}
    for n in range(1, limit+1):
        commands = {k: (n, v) for k,v in checks.items() if rows[k]["tree"] is None}
        if not commands:
            break
        for k, trees in solve(model, commands):
            rows[k].update(through=n, tree=trees[0] if trees else None)
        print(n, "nodes,", len(commands), "queries,", sum(not r["tree"] for r in rows.values()),
              "still empty", flush=True)
        (out/"results.json").write_text(json.dumps(dict(limit=limit, model=sha256(model.encode()).hexdigest(),
            alloy=SHA, changes=changes, results=rows), indent=2)+"\n")
    html = ['''<!doctype html><meta charset=utf-8><title>Shared CGELBank model</title>
<style>body{max-width:58rem;margin:3em auto;font:17px/1.5 system-ui;color:#183448}
details{padding:.5em;border-top:1px solid #ccd}pre{background:#eff4f6;padding:1em}
summary{cursor:pointer}code{overflow-wrap:anywhere}</style><h1>Shared CGELBank model</h1>
<p>First witness by total node count. Empty searches apply only to this fragment.
Omissions isolate one failed rule. Controls require a feature. Mixed tests require both features anywhere
in the tree. Before and after show one-sided differences under a replacement.
Revised checks that the new rules admit a tree. These are structural possibilities, without lexical judgments.</p>''']
    for k, row in rows.items():
        tree = row["tree"]
        label = str(len(tree))+" nodes" if tree else f"empty through {limit}"
        print(k, label)
        html.append(f"<details><summary>{k.replace('_',' ')} · {label}</summary>"
                    f"<code>{escape(row['predicate'])}</code><pre>{escape(render(tree)) if tree else ''}</pre></details>")
    (out/"index.html").write_text("\n".join(html)+"\n")
    return rows


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--model", type=Path, default=MODEL)
    cli.add_argument("--max", type=int, default=12)
    cli.add_argument("--out", type=Path, required=True)
    cli.add_argument("--replace", nargs=2, metavar=("RULE","PREDICATE"))
    args = cli.parse_args()
    if args.max < 1:
        cli.error("positive bound required")
    args.out.mkdir(parents=True)
    run(args.model.read_text(), dict([args.replace]) if args.replace else CHANGES, args.max, args.out)
