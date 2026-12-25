"""Check the two directions of §5.1 on separate inputs. Emit aggregate counts only."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys


def blocks(path):
    with path.open(encoding="utf-8", newline="") as source:
        buf = []
        for line in source:
            if line.strip():
                buf.append(line)
            elif buf:
                yield "".join(buf)
                buf = []
        if buf:
            yield "".join(buf)


def has_host(n, label):
    # Candidate spine in Manual/Graph.lean. The immediate parent cannot
    # receive the second edge. Occupancy and ordering are separate tests.
    p = n.parent
    want = "NP" if label == "Det-Head" else "Nom"
    while p and p.cat == "Nom" and p.fn == "Head" and p.parent:
        p = p.parent
        if p.cat == want:
            return True
    return False


def slots(n):
    """Higher Nom hosts with no other integrated daughter on this Head path."""
    p = n.parent
    while p and p.cat == "Nom" and p.fn == "Head" and p.parent:
        p = p.parent
        if p.cat == "Nom" and sum(c.fn not in {"Supplement", "Vocative"} for c in p.kids) == 1:
            yield p


def check(path, converter, source, folder=None):
    counts = Counter()
    for block in blocks(path):
        counts["blocks"] += 1
        if source == "CGELBank":
            canonical, _ = converter.canonicalize(block, superlatives=False)
            view = converter.cgelbank_view(canonical)
            counts["changed"] += canonical != block
            counts["mismatch"] += view != block
            if view != block:
                a,b = (list(converter.parse(s).walk()) for s in (block, view))
                if len(a) != len(b):
                    counts["size_change"] += 1
                else:
                    for x,y in zip(a,b):
                        if x.fn != y.fn:
                            counts[f"{x.cat} {x.fn} -> {y.fn}"] += 1
        else:
            view = converter.cgelbank_view(block)
            canonical, _ = converter.canonicalize(view, superlatives=False)
            counts["changed"] += view != block
            counts["mismatch"] += canonical != block
        root = converter.parse(block)
        if root is None:
            raise ValueError(f"unparsed record {counts['blocks']}")
        missing = []
        for n in root.walk():
            if n.fn in converter.LEGACY:
                counts["input_compound"] += 1
            if source == "FHT" and (label := converter.fused_role(n)):
                counts[label] += 1
                # Conditional expanded-graph diagnostics only. Keep these
                # separate from absent ancestors and from FHT acceptance.
                if label == "Mod-Head" and has_host(n, label):
                    available = sum(1 for _ in slots(n))
                    if available == 0:
                        counts["expanded_all_hosts_occupied"] += 1
                    elif available > 1:
                        counts["expanded_multiple_required_slots"] += 1
                if not has_host(n,label):
                    missing.append(dict(path=n.path(), label=label, category=n.cat))
                    counts[f"outside_host {label} {n.parent.cat}/{n.cat}"] += 1
        counts["outside_host_blocks"] += bool(missing)
        if missing and folder is not None:
            key = str(counts["blocks"]-1)
            (folder/f"{key}-base.cgel").write_text(block+"\n")
            (folder/f"{key}-view.cgel").write_text(view+"\n")
            (folder/f"{key}.json").write_text(json.dumps(missing,indent=2)+"\n")
    return dict(source=source, file=path.name, sha256=sha256(path.read_bytes()).hexdigest(),
                counts=counts)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("converter", type=Path)
    cli.add_argument("--cgel", type=Path, nargs="+", default=[])
    cli.add_argument("--fht", type=Path, nargs="+", default=[])
    cli.add_argument("--challenges",type=Path,help="new local directory for FHT examples and paths")
    args = cli.parse_args()
    if args.challenges:
        if len(args.fht) != 1:
            cli.error("challenges require exactly one FHT dataset")
        args.challenges.mkdir(parents=True)
    if not args.cgel and not args.fht:
        cli.error("specify at least one dataset")
    sys.path.insert(0,str(args.converter.resolve()))
    import fusion_standard as converter
    results = [check(p,converter,s,args.challenges) for s,files in (("CGELBank",args.cgel),("FHT",args.fht)) for p in files]
    print(json.dumps(dict(converter=sha256(Path(converter.__file__).read_bytes()).hexdigest(),
                          results=results), indent=2))
