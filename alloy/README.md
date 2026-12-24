# Testing a change to the annotation rules

[Alloy](https://alloytools.org/) searches for a tree where two proposed rules give
different answers. It checks both directions, then runs a positive control. Each
example is minimal by **total node count within the modeled fragment**. Words
are supplied after solving. They have no bearing on the search.

From the repository root, with Python 3.10+ and Java 21 on the path, run

```sh
python3 -B alloy/compare.py --out /tmp/cgel-examples
python3 -B alloy/test_compare.py
```

Choose a fresh output directory. Open its `index.html` to inspect individual
trees. The JSON records the predicates, model and solver distribution hashes,
all satisfiable sizes and one minimum example per direction. Files in CGELBank
format can be checked individually. Without `--out` the program prints the
differences in the terminal. The tool downloads Alloy 6.2.0 from Maven Central
on first use and verifies its SHA-256. Set `ALLOY_JAR` to a local copy for
offline use. There are no Python package dependencies for the search.

## Try a revision

Suppose we require a fused head to precede its sisters. In this fragment every
ordinary modifier precedes the Head. The extra condition is therefore that a
fused head has no sister at its own level. In [revisions.als](revisions.als)
`ordered` adds this condition to `binaryWithDet`. Try both directions.

```sh
python3 -B alloy/compare.py --compare binaryWithDet ordered --max 11
python3 -B alloy/compare.py --compare ordered binaryWithDet --max 11
```

To test a different proposal, copy the model, keep the original predicate
unchanged and append a zero-argument predicate. For example, to test a ban
on *all* intervening VPs above stranded *to*, append

```alloy
pred adjacent { toAfter and no VP.side }
```

Then run

```sh
python3 -B alloy/compare.py --model /tmp/proposal.als --compare toAfter adjacent
```

The driver supplies the run commands. A shared `fact` constrains **both**
versions, so put disputed conditions in predicates. Use `--where NAME` to
restrict both sides to the same question. The custom control tests the
new predicate alone. If a control is empty, check the scope and background
constraints before interpreting an empty difference. Keep the fragment's
vocabulary and edge conventions when using the supplied renderer.

## Results through 11 nodes

Each of the six comparisons ran 33 searches, one per exact size from 1 to 11
for each direction and the control. All controls had solutions. A dash means
no example within these bounds. Each number is the smallest satisfying size.

| Case | Only before | Only after | Control | What changed |
| --- | ---: | ---: | ---: | --- |
| subject | 4 | — | 6 | Disallow a bare coordinator as subject. |
| stranding | — | 7 | 4 | Allow a higher modified VP in *not to*. |
| dependency | 10 | — | 11 | Reserve the generic preposing label for non-inversions in this fragment. |
| fusion | 9 | 10 | 10 | Compare a grandparent drawing with a binary expanded graph. |
| ordering | 9 | — | 7 | Add the first-daughter constraint to the binary analysis. |
| collision | 10 | — | 7 | Add source category restrictions when looking for two distinct labelings with the same §5.1 output. |

The first two comparisons reproduce changes between `11a4c08` and
`5259c69`. The others are diagnostic comparisons. They do not establish
that a proposed rule should be adopted.

### Four trees for *the living dead*

Start at the outer Nom and count down the Head path. The DP *the* is
constant. Each tree marks the AdjP *living* as Mod and the AdjP *dead*
as Mod-Head. The last column counts notices from the Python validator.

| Generated file stem | Nom layers | Parent of *living* | Parent of *dead* | Lean raw graph | Python notices |
| --- | ---: | ---: | ---: | --- | ---: |
| fusion_removed-A | 2 | 1 | 2 | fails | 0 |
| ordering_removed-A | 2 | 2 | 2 | passes | 2 |
| fusion_added-A | 3 | 2 | 3 | passes | 1 |
| fusion_control-A | 3 | 1 | 3 | passes | 0 |

Two decisions matter. The binary interpretation requires a Nom with room for
the restored modifier edge. The reference validator also checks that a fused
daughter comes first. At two levels, placing *living* high fills the only
potential host. Placing it low puts a sister before the fused head. At three
levels, placing *living* high leaves the middle Nom available, and both
implementations accept the example. This is a comparison of implementations.
The manual does not thereby acquire a three-layer requirement.

### What the other examples establish

* In *Is Kim ready?* the same indexed auxiliary and Head gap satisfy both
  `Dependency.verifies` tests for preposing and auxiliary inversion. In the
  control *Sam Kim saw*, only preposing applies to the object gap. Both
  readings were replayed separately at their actual paths. Overlap can be
  intentional when one description is more specific. No contradiction follows.
* Two generated trees for *old red car* differ in which Nom bears Mod-Head.
  Both pass the Lean raw audit. Python reports four and two notices.
  The §5.1 converter collapses them to one tree. Neither source satisfies
  the reference category restrictions. The result exposes the importance of
  the source domain. It supplies no evidence of a collision on conforming
  CGELBank analyses.
* The Python validator reports one notice for the coordinator subject and
  one for *not to*. The latter reflects its immediate-clause condition.
  The higher VP is an explicit interpretation in the revised Lean companion.

## Limits and replay

The model has ordered primary trees with a Head and at most one other
daughter, a fixed vocabulary, no supplements and no coordination subtrees.
The dependency examples have one index and one gap. The nominal fragment
has one Nom chain, up to one modifier-head and one determiner-head per
labeling, and only DP as a determiner phrase. Its permissive model also
allows a Nom to bear Mod-Head. The restricted variant admits only AdjP in
that function among these categories. The two labelings share all nodes,
categories and primary edges. Node order is a solver symmetry break. Any
such tree can be numbered by visiting the head subtree first. Surface
precedence is fixed separately by the renderer.

These predicates cover selected conditions. They omit much of the manual.
An example shows a difference between the specified predicates. An empty
bounded search gives no universal guarantee. A raw audit leaves analyst
decisions open. No corpus searches or prevalence estimates enter the results.

To replay the full default export, use the two Lean checkouts separately.
Some files deliberately fail, so the batch command returns status 1. Inspect
each record. The Python replay needs pylatexenc and a local CGELBank checkout.
The optional converter argument requires a local FHT implementation and
the complete default export.

```sh
./Manual/check.sh --audit /tmp/cgel-examples/*.cgel
python3 -B alloy/replay.py /tmp/cgel-examples /path/to/cgel
python3 -B alloy/replay.py /tmp/cgel-examples /path/to/cgel --fht /path/to/cgel-treebank
```

The reference was [cgel.py at d0a2c2d](https://github.com/nert-nlp/cgel/blob/d0a2c2d/cgel.py#L1099).
The replay used `fusion_standard.py` with SHA-256
`201374db676275a1359cc87669fecb3bcd0434cefeb84f65751cfa28a782c3f8`
and the superlative reanalysis disabled. Only constructed examples were supplied.
