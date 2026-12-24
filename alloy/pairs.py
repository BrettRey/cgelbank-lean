"""Materialize the validator-silent challenges from a local corpus report."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys


def pairs(report, source, paths, out):
    sys.path.insert(0, str(source.resolve()))
    import cgel
    if sha256(Path(cgel.__file__).read_bytes()).hexdigest() != report["files"]["cgel.py"]:
        raise ValueError("validator changed")
    trees = {}
    for path in paths:
        if sha256(path.read_bytes()).hexdigest() != report["files"][path.name]:
            raise ValueError(f"dataset changed: {path.name}")
        with path.open() as f:
            for t in cgel.trees(f, check_format=True):
                key = path.name, t.sentid
                if key in trees:
                    raise ValueError(f"ambiguous identifier: {key}")
                trees[key] = t
    for i,e in enumerate(report["edits"]):
        if e["validator"] != "clean" or e["result"] == "allowed":
            continue
        t = trees[e["file"], e["sentence"]]
        node = t.tokens[e["node"]]
        if node.deprel != e["old"] or node.head != e["parent"]:
            raise ValueError("edit does not match original")
        prefix = f"{i:05d}-{e['result']}"
        for tag,role in [("source",e["old"]), ("edited",e["new"])]:
            node.deprel = role
            (out/f"{prefix}-{tag}.cgel").write_text(t.draw(include_metadata=True)+"\n\n")
        node.deprel = e["old"]


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("report", type=Path)
    cli.add_argument("source", type=Path)
    cli.add_argument("files", type=Path, nargs="+")
    cli.add_argument("--out", type=Path, required=True)
    args = cli.parse_args()
    args.out.mkdir(parents=True)
    pairs(json.loads(args.report.read_text()), args.source, args.files, args.out)
