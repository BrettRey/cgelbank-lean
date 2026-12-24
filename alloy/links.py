"""A separate multiple-dependency variant of the shared model."""
import argparse
from pathlib import Path
from xml.etree import ElementTree as ET

import interact
from bounds import series


def extend():
    # Keep the one-index baseline byte-identical for timed comparisons.
    source = interact.MODEL.read_text()
    start = source.index("    lone kind.KGAP")
    end = source.index("    all n: role.RMarker", start)
    source = source[:start] + source[end:]
    start = source.index("pred dependency {")
    end = source.index("// Examples of replacement",start)
    source = source[:start] + source[end:]
    for old,new in [
        ("host: lone Node", "host: lone Node, anchor: lone Node"),
        ("role.RPredComp | n.kind in KNP", "role.RPredComp | n.kind in KGAP+KNP"),
        ("RObj_ind+RSubj) | n.kind in KNP", "RObj_ind+RSubj) | n.kind in KGAP+KNP"),
    ]:
        if source.count(old)!=1:
            raise ValueError(f"unexpected model near {old}")
        source = source.replace(old,new)
    return source + (interact.HERE/"links.als").read_text()


def decode(path):
    tree = interact.read_tree(path)
    fields = ET.parse(path).getroot().find("instance")
    def mapping(label):
        return {t[-2].get("label"):t[-1].get("label")
                for t in fields.find(f"field[@label='{label}']").findall("tuple")}
    nodes = list(mapping("First").values())
    nxt = mapping("Next")
    while nodes[-1] in nxt:
        nodes.append(nxt[nodes[-1]])
    links = sorted([nodes.index(g),nodes.index(a)] for g,a in mapping("anchor").items())
    assert {g for g,a in links} == {i for i,n in enumerate(tree) if n[0]=="GAP"}
    assert {a for g,a in links} == {i for i,n in enumerate(tree) if n[1]=="Prenucleus"}
    return dict(tree=tree, links=links)


def fixture():
    # The dependency pattern of (41) with an NP front, as printed.
    # Who is that child? Two full NPs, the second with a determiner.
    rows = [
        ("Clause",None,None), ("NP","Prenucleus",0), ("Clause","Head",0),
        ("Nom","Head",1), ("V_aux","Prenucleus",2), ("Clause","Head",2),
        ("N_pro","Head",3), ("NP","Subj",5), ("VP","Head",5),
        ("DP","Det",7), ("Nom","Head",7), ("GAP","Head",8),
        ("GAP","PredComp",8), ("D","Head",9), ("N","Head",10)]
    return pin(rows)


def pin(rows):
    bindings = ["n0=root"] + [f"n{i}=ord/next[n{i-1}]" for i in range(1,len(rows))]
    facts = [f"n{i}.kind=K{c}" + (f" and n{i}.up=n{p} and n{i}.role=R{r}" if i else "")
             for i,(c,r,p) in enumerate(rows)]
    return len(rows), "let " + ", ".join(bindings) + " | {\n" + "\n".join(facts) + "\n}"


def controls():
    # Keep primary structure fixed. Only anchor assignments can vary.
    twins = [
        ("Coordination",None,None), ("Clause","Coordinate",0), ("Clause","Coordinate",0),
        ("V_aux","Prenucleus",1), ("Clause","Head",1),
        ("V_aux","Prenucleus",2), ("Clause","Head",2),
        ("NP","Subj",4), ("VP","Head",4), ("NP","Subj",6), ("VP","Head",6),
        ("Nom","Head",7), ("GAP","Head",8), ("Nom","Head",9), ("GAP","Head",10),
        ("N_pro","Head",11), ("N_pro","Head",13)]
    question = [
        ("Clause",None,None), ("NP","Prenucleus",0), ("Clause","Head",0),
        ("Nom","Head",1), ("V_aux","Prenucleus",2), ("Clause","Head",2),
        ("N_pro","Head",3), ("NP","Subj",5), ("VP","Head",5),
        ("Nom","Head",7), ("GAP","Head",8), ("Clause","Comp",8),
        ("N_pro","Head",9), ("Coordination","Head",11),
        ("VP","Coordinate",13), ("VP","Coordinate",13),
        ("V","Head",14), ("GAP","Obj",14), ("V","Head",15), ("GAP","Obj",15)]
    objects = [
        ("Clause",None,None), ("NP","Subj",0), ("VP","Head",0), ("Nom","Head",1),
        ("V","Head",2), ("NP","Obj_ind",2), ("Coordination","Obj_dir",2),
        ("N","Head",3), ("Nom","Head",5), ("NP","Coordinate",6), ("NP","Coordinate",6),
        ("N","Head",8), ("Nom","Head",9), ("Nom","Head",10),
        ("N","Head",12), ("N","Head",13)]
    for name,rows,test in [
        ("twins",twins,"linked and twoInversions"),
        ("crossed",twins,"typed and sharing and twoInversions and not domain"),
        ("combinedFixed",question,"linked and mixed"),
        ("objectsFixed",objects,"linked and fullObjects")]:
        n,expr = pin(rows)
        yield name,n,f"({expr}) and {test}"


def jobs():
    model = extend()
    base = interact.holds(["dependency"])
    size, fixed = fixture()
    for name,n,question in [
        ("copula",size,f"({fixed}) and linked"),
        ("swapped",size,f"({fixed}) and domain and sharing and not typed"),
        ("twoAux",17,"linked and twoInversions"),
        ("wrongClause",17,"typed and sharing and twoInversions and not domain"),
        ("oneFront",14,"linked and sharedObject"),
        ("combined",20,"linked and mixed"),
        ("completeClause",16,"linked and fullObjects"),
        ("fusedQuestion",16,"linked and bothGaps and some fused"),
        *controls(),
    ]:
        yield (name,model,base+" and ("+question+")",decode),n


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("out",type=Path)
    cli.add_argument("--solver",default="glucose")
    args = cli.parse_args()
    args.out.mkdir(parents=True)
    for job,n in jobs():
        series(job,args.out,n,n,45,args.solver)
