"""Find single-function changes in complete subtrees, replayed in the source sentence."""
import argparse
from collections import Counter, defaultdict
from contextlib import redirect_stderr
from copy import deepcopy
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET

from interact import CHANGES, MODEL, RULES, SHA, holds, read_tree, solve


def instrument(model, changes):
    for r,new in changes.items():
        if r not in RULES or not re.fullmatch("[A-Za-z][A-Za-z0-9_]*", new):
            raise ValueError("invalid replacement")
    revised = "".join(f"    T{r} in Audit.passes iff ({holds([r])} and {new})\n"
                      for r,new in changes.items())
    names = ", ".join("T"+r for r in RULES)
    return model + f"""
abstract sig Test {{}}
one sig {names} extends Test {{}}
one sig Audit {{ bad, passes: set Test }}
fact Results {{
    lone Audit.bad
    Audit.passes in {" + ".join("T"+r for r in changes)}
{revised}
""" + "".join(f"    T{r} in Audit.bad iff not {r}\n" for r in RULES) + "}\n"


def freeze(shape):
    # Refer to nodes by position in the total order, independent of atom names.
    names = ["n"+str(i) for i in range(len(shape))]
    bindings = ["n0 = root"] + [f"{n} = ord/next[{names[i]}]" for i,n in enumerate(names[1:])]
    constraints, roles = [], []
    for n,(cat,role,parent) in zip(names,shape):
        constraints.append(f"{n}.kind = K{cat}")
        if parent >= 0:
            constraints.append(f"{n}.up = {names[parent]}")
            roles.append(f"{n}->R{role.replace('-', '_')}")
    # Force the unchanged seed to pass all tests. Changes may fail one.
    constraints += ["let delta = role - (" + " + ".join(roles) + ") | "
                    "(no delta and no Audit.bad) or (one delta and delta.Role in kids[root])"]
    return "let " + ", ".join(bindings) + " | {\n" + "\n".join(constraints) + "\n}"


def decode(path):
    field = ET.parse(path).getroot().find("instance/field[@label='bad']")
    failed = [t[-1].get("label").split("$")[0][1:] for t in field.findall("tuple")]
    passes = ET.parse(path).getroot().find("instance/field[@label='passes']")
    return read_tree(path), failed[0] if failed else None, {t[-1].get("label").split("$")[0][1:] for t in passes.findall("tuple")}


def windows(t, limit, model, counts):
    cats = set(re.findall(r"\bK(\w+)", model))
    roles = {r.replace("_Head", "-Head") for r in re.findall(r"\bR(\w+)", model)}
    for root in t.tokens:
        if not t.children[root]:
            continue
        ids = [root]
        for i in ids:
            ids.extend(t.children[i])
            if len(ids) > limit:
                break
        if len(ids) > limit:
            counts["too_large"] += 1
            continue
        nodes = [t.tokens[i] for i in ids]
        shape = tuple((n.constituent, n.deprel if j else "", ids.index(n.head) if j else -1)
                      for j,n in enumerate(nodes))
        if any(c not in cats or (r and r not in roles) for c,r,_ in shape):
            counts["outside_vocabulary"] += 1
            continue
        indexed = [j for j,n in enumerate(nodes) if n.label]
        if indexed or any(c == "GAP" or r == "Prenucleus" for c,r,_ in shape):
            if (len(indexed) != 2 or len({nodes[j].label for j in indexed}) != 1 or
                not any(shape[j][0] == "GAP" for j in indexed) or
                not any(shape[j][1] == "Prenucleus" for j in indexed) or
                sum(n.label == nodes[indexed[0]].label for n in t.tokens.values()) != 2):
                counts["unsupported_link"] += 1
                continue
        if nodes[0].deprel.endswith("-Head"):
            counts["external_fusion"] += 1
            continue
        yield shape, ids


def validate(cgel, t):
    cgel.nWarn = 0
    log = StringIO()
    try:
        with redirect_stderr(log):
            t.draw()
            n = t.validate()
        return "clean" if n == 0 else "notice"
    except AssertionError:
        return "assertion"


def classify(failures):
    # A primary tree can admit multiple secondary graphs. A valid graph
    # overrides any failed attachment. Report alternative diagnoses together.
    return "allowed" if None in failures else "+".join(sorted(failures))


def run(source, paths, limit, out, model, changes):
    if not __debug__:
        raise RuntimeError("enable Python assertions")
    sys.path.insert(0, str(source.resolve()))
    import cgel
    if Path(cgel.__file__).resolve() != (source/"cgel.py").resolve():
        raise RuntimeError("wrong validator")
    grouped = defaultdict(list)
    counts = Counter()
    files = {"cgel.py": sha256(Path(cgel.__file__).read_bytes()).hexdigest()}
    for path in paths:
        files[path.name] = sha256(path.read_bytes()).hexdigest()
        with path.open() as f:
            for t in cgel.trees(f, check_format=True):
                counts["sentences"] += 1
                if validate(cgel, t) != "clean":
                    counts["source_flagged"] += 1
                    continue
                for shape, ids in windows(t, limit, model, counts):
                    grouped[shape].append((path.name, t, ids))
    shapes = sorted(grouped, key=lambda s:(len(s),s))
    print(counts, len(shapes), "shapes", sum(map(len,grouped.values())), "occurrences", flush=True)
    rows, seeds = [], []
    for start in range(0,len(shapes),30):
        cmds = {f"seed{i}": (len(s),freeze(s)) for i,s in enumerate(shapes[start:start+30], start)}
        for name, instances in solve(instrument(model, changes), cmds, 0, decode):
            shape = shapes[int(name[4:])]
            edits = defaultdict(set)
            passes = defaultdict(set)
            admitted = False
            for tree, failure, revised in instances:
                if [(c,p) for c,_,p,_ in tree] != [(c,p) for c,_,p in shape]:
                    raise ValueError("topology changed")
                delta = [(i,r) for i,(_,r,_,_) in enumerate(tree) if shape[i][1] != r]
                if not delta:
                    assert failure is None
                    admitted = True
                    passes[None].update(revised)
                else:
                    (i,r), = delta
                    assert shape[i][2] == 0
                    edits[i,r].add(failure)
                    passes[i,r].update(revised)
            if not admitted:
                counts["outside_model"] += len(grouped[shape])
                continue
            counts["accepted_shapes"] += 1
            counts["accepted_windows"] += len(grouped[shape])
            for path,t,ids in grouped[shape]:
                seeds.append(dict(file=path, sentence=t.sentid, parent=ids[0], size=len(shape),
                                  lost=sorted(set(changes)-passes[None])))
                for i,r in sorted(edits):
                    reason = classify(edits[i,r])
                    changed = deepcopy(t)
                    changed.tokens[ids[i]].deprel = r
                    block = changed.draw(include_metadata=True)+"\n\n"
                    replay, = cgel.trees(StringIO(block), check_format=True)
                    assert replay.sentence(gaps=True, punct=False) == t.sentence(gaps=True, punct=False)
                    status = validate(cgel, replay)
                    rows.append(dict(file=path, sentence=t.sentid, parent=ids[0], node=ids[i],
                                     size=len(shape), category=shape[0][0], child=shape[i][0],
                                     old=shape[i][1], new=r, result=reason, validator=status,
                                     revised=sorted(passes[i,r])))
                    if status == "clean" and reason != "allowed":
                        folder = out/reason
                        folder.mkdir(exist_ok=True)
                        if not (folder/"source.cgel").exists():
                            (folder/"source.cgel").write_text(t.draw(include_metadata=True)+"\n\n")
                            (folder/"edited.cgel").write_text(block)
        print(start+len(cmds), "shapes checked,", len(rows), "edits", flush=True)
    report = dict(limit=limit, files=files, model=sha256(model.encode()).hexdigest(),
                  alloy=SHA, counts=counts, changes=changes, seeds=seeds, edits=rows)
    (out/"corpus.json").write_text(json.dumps(report,indent=2)+"\n")
    print(counts)
    print(Counter((r["result"],r["validator"]) for r in rows))
    return report


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("source", type=Path, help="local nert-nlp/cgel checkout")
    cli.add_argument("files", nargs="+", type=Path)
    cli.add_argument("--max", type=int, default=11)
    cli.add_argument("--replace", nargs=2, metavar=("RULE","PREDICATE"))
    cli.add_argument("--model", type=Path, default=MODEL)
    cli.add_argument("--out", type=Path, required=True)
    args = cli.parse_args()
    if args.max < 2:
        cli.error("minimum subtree size is two")
    args.out.mkdir(parents=True)
    run(args.source, args.files, args.max, args.out, args.model.read_text(),
        dict([args.replace]) if args.replace else CHANGES)
