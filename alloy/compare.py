#!/usr/bin/env python3
"""Find minimum-node changes between two Alloy predicates."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
from urllib.request import urlopen
import xml.etree.ElementTree as ET

from display import page
import structures

HERE = Path(__file__).resolve().parent
SHA = "6037cbeee0e8423c1c468447ed10f5fcf2f2743a2ffc39cb1c81f2905c0fdb9d"
URL = ("https://repo.maven.apache.org/maven2/org/alloytools/"
       "org.alloytools.alloy.dist/6.2.0/org.alloytools.alloy.dist-6.2.0.jar")
# Conjoin the same question to each version. Check that the revised
# background still admits an example independently of the question.
CASES = {
    "subject": ("subjectBefore", "subjectAfter", "coordinatorSubject", "subjectAfter"),
    "stranding": ("toBefore", "toAfter", None, "toBefore"),
    "dependency": ("preposed", "preposedExclusive", "auxiliary", "preposedExclusive"),
    "fusion": ("drawingWithDet", "binaryWithDet", None, "jointModified"),
    "ordering": ("binaryWithDet", "ordered", None, "ordered"),
    "collision": ("collision", "restrictedCollision", None, "activePair"),
}


def alloy():
    jar = Path(os.getenv("ALLOY_JAR", Path.home()/".cache/cgelbank-alloy/alloy.jar"))
    if not jar.exists() and "ALLOY_JAR" not in os.environ:
        with urlopen(URL, timeout=60) as response:
            data = response.read()
        if hashlib.sha256(data).hexdigest() != SHA:
            raise ValueError("unexpected Alloy download checksum")
        jar.parent.mkdir(parents=True, exist_ok=True)
        jar.write_bytes(data)
    if hashlib.sha256(jar.read_bytes()).hexdigest() != SHA:
        raise ValueError(f"expected Alloy 6.2.0 at {jar} with SHA-256 {SHA}")
    return jar


def render(xml):
    """Use deterministic example lexemes only after solving the structure."""
    instance = ET.parse(xml).getroot().find("instance")

    def mapping(name):
        field = instance.find(f"field[@label='{name}']")
        return {a.get("label"): b.get("label") for a, b in field.findall("tuple")}

    if instance.find("field[@label='up']") is not None:
        return structures.render(mapping)
    kind = {n: k.split("$")[0][1:] for n, k in mapping("kind").items()}
    h, side = mapping("h"), mapping("side")
    mh, dh = mapping("mh"), mapping("dh")
    root, = set(kind) - set(h.values()) - set(side.values())
    indexed = "Gap" in kind.values()
    words = dict(N="Kim", V="sleeps", Coordinator="and", Sdr="to" if root not in side else "that",
                 Vaux="is", Adv="not", Adj="ready", D="the")
    if kind[root] == "NP":
        words["N"] = "car"
    if indexed and "Vaux" not in kind.values():
        words["V"] = "saw"

    def tree(label):
        tokens = []
        adjectives = iter(["old", "red"] if "N" in kind.values() else ["living", "dead"])
        names = iter(["Sam", "Kim"])

        def visit(n, level):
            k = kind[n]
            prefix = "x / " if indexed and n == side[root] else ""
            cat = {"Gap":"GAP", "Vaux":"V_aux"}.get(k, k)
            if k == "Gap":
                tokens.append("--")
                return "(x / GAP)"
            out = "(" + prefix + cat
            if n not in h:
                if k == "Adj" and kind[root] == "NP":
                    word = "dead" if n == h.get(mh.get(label)) else next(adjectives, "other")
                elif k == "N" and indexed and "Vaux" not in kind.values():
                    word = next(names)
                else:
                    word = words[k]
                tokens.append(word)
                out += ' :t "' + word + '"'
                out += {"is":' :l "be" :xpos "VBZ"', "sleeps":' :l "sleep" :xpos "VBZ"',
                        "saw":' :l "see" :xpos "VBD"'}.get(word, "")
            else:
                head = h[n]
                role = ("Mod-Head" if head == mh.get(label) else "Det-Head" if head == dh.get(label)
                        else "Marker-Head" if kind[head] == "Sdr" else "Head")
                children = [(role, head)]
                if n in side:
                    dep = side[n]
                    if k == "VP" and indexed:
                        children.append(("Obj" if kind[dep] == "Gap" else "PredComp", dep))
                    else:
                        fn = {"Clause":"Prenucleus" if indexed and n == root else "Subj",
                              "Nom":"Mod", "NP":"Det", "VP":"Mod"}[k]
                        children.insert(0, (fn, dep))
                for fn, child in children:
                    out += "\n" + "    " * level + ":" + fn + " " + visit(child, level+1)
            return out + ")"
        body = visit(root, 1)
        text = " ".join(w for w in tokens if w != "--")
        return f"# sent_id = probe\n# sent_num = 1\n# text = {text}\n# sent = {' '.join(tokens)}\n{body}\n\n"

    trees = {"A": tree("A$0")}
    if "B$0" in mh or "B$0" in dh:
        trees["B"] = tree("B$0")
    return trees


def search(model, cases, limit):
    queries = {}
    for case, (old, new, focus, control) in cases.items():
        for direction, expr in [("removed", f"{old} and not {new}"),
                                ("added", f"{new} and not {old}"), ("control", control)]:
            if expr:
                key = case + "_" + direction
                queries[key] = expr + (f" and {focus}" if focus and direction != "control" else "")
    commands = {f"{key}_{n}": f"run {{ {expr} }} for exactly {n} Node"
                for key, expr in queries.items() for n in range(1, limit+1)}
    with tempfile.TemporaryDirectory() as tmp:
        src, out = Path(tmp)/"revisions.als", Path(tmp)/"results"
        src.write_text(model + "\n" + "\n".join(f"{k}: {v}" for k,v in commands.items()))
        subprocess.run(["java", "-Xmx1g", "-jar", str(alloy()), "exec", "-q", "-t", "xml",
                        "-c", "*", "-o", str(out), str(src)], check=True, timeout=300)
        receipt = json.loads((out/"receipt.json").read_text())["commands"]
        if set(receipt) != set(commands):
            raise RuntimeError("incomplete Alloy run or unexpected run commands in model")
        findings = {}
        for key, expr in queries.items():
            hits = []
            for n in range(1, limit+1):
                name = f"{key}_{n}"
                xml = out/f"{name}-solution-0.xml"
                result = receipt[name]
                if (result["scopes"] != [f"exactly {n} Node"] or
                        bool(result.get("solution")) != xml.is_file()):
                    raise RuntimeError(f"invalid receipt for {name}")
                if xml.exists():
                    hits.append(n)
            trees = render(out/f"{key}_{hits[0]}-solution-0.xml") if hits else {}
            findings[key] = dict(predicate=expr, sizes=hits, trees=trees)
        return dict(limit=limit, model_sha256=hashlib.sha256(model.encode()).hexdigest(),
                    alloy_sha256=SHA, results=findings)


def suite(limit):
    report = search((HERE/"revisions.als").read_text(), CASES, limit)
    extra = search((HERE/"structures.als").read_text(), structures.CASES, limit)
    report["structures_sha256"] = extra["model_sha256"]
    report["results"].update(extra["results"])
    return report


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--model", type=Path)
    cli.add_argument("--max", type=int, default=11, metavar="N")
    cli.add_argument("--out", type=Path, help="new directory for report and .cgel files")
    group = cli.add_mutually_exclusive_group()
    group.add_argument("--case", choices=CASES | structures.CASES)
    group.add_argument("--compare", nargs=2, metavar=("OLD","NEW"))
    cli.add_argument("--where", help="restrict both sides to this predicate")
    args = cli.parse_args()
    extended = args.case in structures.CASES or (args.model and args.model.name == "structures.als")
    cases = structures.CASES if extended else CASES
    model = args.model or HERE/("structures.als" if extended else "revisions.als")
    if args.max < 1:
        cli.error("positive bound required")
    if args.where and not args.compare:
        cli.error("--where requires --compare")
    if args.compare:
        old, new = args.compare
        if not all(re.fullmatch("[A-Za-z][A-Za-z0-9_]*", x) for x in (old,new,args.where or old)):
            cli.error("use zero-argument predicate names")
        cases = {"custom": (old, new, args.where, new)}
    elif args.case:
        cases = {args.case: (CASES | structures.CASES)[args.case]}
    if args.out and args.out.exists():
        cli.error("choose a new output directory")
    report = (search(model.read_text(), cases, args.max)
              if args.case or args.compare or args.model else suite(args.max))
    if args.out:
        args.out.mkdir(parents=True)
        (args.out/"index.html").write_text(page(report))
        (args.out/"report.json").write_text(json.dumps(report, indent=2)+"\n")
    print(f"Alloy 6.2.0 | exact node counts 1–{args.max} | first witness per minimum")
    for name, r in report["results"].items():
        print(name, r["sizes"] or "none within bound")
        for label, tree in r["trees"].items():
            if args.out:
                (args.out/f"{name}-{label}.cgel").write_text(tree)
            elif not name.endswith("_control"):
                print(tree.rstrip())


if __name__ == "__main__":
    main()
