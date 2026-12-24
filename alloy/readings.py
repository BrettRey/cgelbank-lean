"""Compare readings and look for two shared-model sources of one §5.1 output."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from interact import HERE, MODEL, SHA, holds, render, solve, read_tree


def paired():
    source = MODEL.read_text()
    # Broaden the candidate labels without assuming the inverse converter.
    # Restrict direct VPs to unary projections of V (a participle is supplied).
    old = """all n: role.RDet_Head | n.kind = KDP
    all n: role.RMod_Head | n.kind = KAdjP"""
    assert source.count(old) == 1
    source = source.replace(old, """all n: role.RDet_Head | n.kind in KDP+KPP+KNP
    all n: role.RMod_Head | n.kind in KAdjP+KDP+KPP+KNP+KVP
    all n: fused & kind.KVP | one kids[n] and kids[n].kind = KV""")
    header, body = source.split("fun root:", 1)
    body = "fun root:" + body
    # Reuse every constraint, including facts, for the second analysis.
    # Rename only local declarations, leaving the order and primary links shared.
    names = re.findall(r"^(?:fun|pred|fact) (\w+)",body,re.M) + ["role","host"]
    assert header.count("host: lone Node") == 1
    header = header.replace("host: lone Node","host: lone Node, roleB: lone Role, hostB: lone Node")
    second = re.sub(r"\b(?:"+"|".join(names)+r")\b", lambda m:m[0]+"B", body)
    return header + body + "\n" + second + "\n" + (HERE/"readings.als").read_text()


def decode(path):
    return [read_tree(path), read_tree(path, "B")]


def questions():
    return {
        "two_labels": "collision",
        "two_graphs": "hostChoice",
        "two_labels_fixed": "collision and readBack",
        "collision_without_layers": "collision and completeNP and fused in kind.KDP",
        "hosts_without_layers": "hostChoice and completeNP",
        "definite_DP": "readBack and some role.RMod_Head and fused in kind.KDP",
        "layered_manner": """root.kind = KVP and
            some v: kids[root] & kind.KVP & role.RHead |
              some (kids[v] & role.RObj & kind.KNP) and some (kids[v] & role.RHead & kind.KV)
              and some a: kids[root] & role.RMod & kind.KAdvP | v in earlier[a]""",
        "det_head": "readBack and some role.RDet_Head",
        "mod_head": "readBack and some role.RMod_Head",
        "both_in_one_tree": "readBack and contrast",
        "coordination": "readBack and embedded",
        "inversion": "readBack and auxiliary",
        "decoder_disagrees": "undeclared",
        "decoder_disagrees_DP": "undeclared and fused in kind.KDP",
        "adjunct_choice": "switch",
        "flat_manner": "manner",
        "flat_comment": "commentReading",
        "flat_manner_no_vp_rule": "manner and not vpLevels",
    }


def formulas(subset=None):
    rows = {}
    for name, pred in questions().items():
        if subset and name not in subset:
            continue
        omit = ["layers"] if name.endswith("_without_layers") else []
        relax = name.endswith("_no_vp_rule")
        background = holds(["vpLevels"] if relax else omit)
        other = " and ".join(r+"B" for r in holds(omit).split(" and "))
        # Use an identical control for single-analysis questions so that B
        # cannot introduce a spurious second reading.
        if not omit and name not in {"two_labels","two_labels_fixed","two_graphs","adjunct_choice"}:
            other = "roleB = role and hostB = host"
        rows[name] = dict(predicate=f"({background}) and ({other}) and ({pred})",
                          through=0, pair=None)
    return rows


def run(limit, folder, subset=None):
    model = paired()
    rows = formulas(subset)
    for n in range(1,limit+1):
        cmds = {k:(n,v["predicate"]) for k,v in rows.items() if not v["pair"]}
        if not cmds:
            break
        for name, hits in solve(model,cmds,decode=decode):
            rows[name].update(through=n,pair=hits[0] if hits else None)
        print(n, len(cmds),flush=True)
    (folder/"readings.json").write_text(json.dumps(dict(alloy=SHA, model=sha256(model.encode()).hexdigest(),
                                        limit=limit, results=rows),indent=2)+"\n")
    for name,row in rows.items():
        print(name, row["through"] if row["pair"] else "empty")
        if row["pair"]:
            a,b = row["pair"]
            print(render(a))
            if a != b:
                print(render(b))
    return rows


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    folder.mkdir(parents=True)
    run(12,folder)
