"""Time each exact scope separately. Stop a series on its first witness."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
from subprocess import TimeoutExpired
from time import monotonic

import interact
import readings


def baseline():
    shared = interact.MODEL.read_text()
    paired = readings.paired()
    queries = interact.queries(interact.CHANGES)
    pairs = readings.formulas()
    for name in ("two_labels", "two_graphs", "two_labels_fixed", "flat_manner"):
        yield name, paired, pairs[name]["predicate"], readings.decode
    for name in ("after_branching", "after_layers", "before_precedence"):
        yield name, shared, queries[name], interact.read_tree


def series(job, folder, start, limit, seconds, solver):
    name, model, expr, decode = job
    timed_out = False
    for n in range(start, limit+1):
        if timed_out and n > 16:
            break
        result = dict(name=name, nodes=n, predicate=expr, model=sha256(model.encode()).hexdigest(),
                      alloy=interact.SHA, solver=solver, timeout=seconds)
        then = monotonic()
        try:
            (_, hits), = interact.solve(model, {name:(n,expr)}, decode=decode,
                                       solver=solver, timeout=seconds)
            result.update(status="sat" if hits else "unsat", witnesses=hits)
        except TimeoutExpired:
            timed_out = True
            result.update(status="timeout")
        result["seconds"] = round(monotonic()-then,3)
        (folder/f"{name}-{n}.json").write_text(json.dumps(result,indent=2)+"\n")
        print(name,n,result["status"],result["seconds"],flush=True)
        if result["status"] == "sat":
            break


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("out",type=Path)
    cli.add_argument("--solver",default="glucose")
    cli.add_argument("--seconds",type=int,default=45)
    cli.add_argument("--jobs",type=int,default=4)
    cli.add_argument("--start",type=int,default=13)
    cli.add_argument("--max",type=int,default=20)
    args = cli.parse_args()
    if args.start < 1 or args.max < args.start or min(args.seconds,args.jobs)<1:
        cli.error("invalid bounds")
    interact.alloy()
    args.out.mkdir(parents=True)
    with ThreadPoolExecutor(args.jobs) as pool:
        tasks = [pool.submit(series,job,args.out,args.start,args.max,args.seconds,args.solver)
                 for job in baseline()]
        for t in tasks:
            t.result()
