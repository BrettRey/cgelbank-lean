# Larger trees and multiple dependencies

The [timing log](timings.tsv) records the exact node count, status, elapsed
seconds, timeout, solver and model hash for each of 80 queries. The counts
include all nodes, including lexical items and gaps. Times include JVM
startup and can reflect contention with other queries. A timeout gives no
answer, even when a smaller size had no solution.

## Extending the seven empty searches

The model hashes and predicates matched the [shared](SHARED.md) and
[paired](READINGS.md) runs through 12 nodes. We tried each exact size
from 13 to 16, continuing through 20 for series without a timeout.

| Query | Outcome |
| --- | --- |
| A tree gained by tightening the binary limit | Empty through 20 |
| A tree gained by tightening the projection constraint | Empty through 20 |
| A tree lost by relaxing first-daughter precedence | Empty through 20 |
| A flat VP with verb, NP object and integrated AdvP | Empty through 20 |
| Two distinct labelings with the same erased tree | Timed out at each size 13–16 |
| Same question with a determiner reading supplied on one side | Timed out at each size 13–16 |
| Two different secondary attachments with the same labels | Timed out at each size 13–16 |

The first three are direction checks. The changes are monotonic by
construction. The last three still have a direct completed search bound
of 12. Each timed-out run had 45 seconds. There were no attempts at
17–20 for those three.

## A smaller question about nominal paths

[spine.als](spine.als) retains only the head paths relevant to a possible
difference. Here is the argument for that reduction within the paired model.

1. Pick a node where the two assignments differ. A fusible phrase under
   Nom cannot be an ordinary Head in this fragment. After erasure the two
   analyses therefore agree on the position of this fused node. Follow
   the successive Head Nom ancestors, stopping at the first NP or the end
   of the chain. Ignore branches outside that path.
2. A Nom that receives the restored Mod edge already has a Head Nom.
   Binary branching leaves room for no other primary core daughter.
   Conversely, if its only core daughter is Head Nom, the layer condition
   requires a restored edge. Call such a Nom a slot. Supplements do not
   enter the count. The slots depend on the common primary tree.
3. A slot can reach only one fused endpoint by following the unique Head
   down the chain. Both assignments must fill each slot. A Det attachment
   can instead go to the NP at the top. There is at most one such NP on
   the chosen path.

The path model makes these conditions explicit. It drops lexical, order
and determiner tests. A single retained chain can be padded with isolated
nodes. For nested fusions, select the chain of the differing endpoint,
treating that endpoint as terminal. The reduction is a written argument.
There is no machine-checked equivalence between the two encodings.

* The path search found no label collision at 13–20 nodes.
* For alternative hosts with labels fixed, the multiple-chain query
  completed at 13–15 and timed out at 16 after 30 seconds. Restricting
  attention to one fused endpoint and at most one NP completed at every
  size from 13 to 20, with no alternative host.
* Removing the requirement to fill slots produced both kinds of
  counterexample in the controls at 13. The controls began at 13, so
  this is not a minimum.

## What the new index model tests

[links.py](links.py) preserves the original model for comparisons and
builds a separate variant with [links.als](links.als). Each gap points
to one overt Prenucleus. Every Prenucleus anchors at least one gap.
The identity of the overt node serves as its index. There is no fixed
limit of one index or one gap. This fragment covers auxiliary inversion,
fronted NP and AdjP dependencies and shared objects in coordinated VPs.
It omits relative dependencies and other kinds of sharing.

The two controlled contrasts keep all categories and primary edges fixed.
The tests enumerate the distinct assignments of indices.

* At 15 nodes the copular question follows the dependency pattern of
  CGELBank v1.2 example (41), with an NP front as printed. The VP contains
  just two gaps. The auxiliary binds the Head gap and the fronted NP binds
  the PredComp gap. Removing the category/function test admits a swap,
  even though both anchors precede the VP and each has exactly one gap.
* At 17 nodes two coordinated clauses each have an inverted auxiliary.
  Swapping their anchors still satisfies the category/function test.
  Requiring each gap to lie in the appropriate clause excludes the swap.

Alloy found a complete clause with a coordinated direct object and an
indirect object at 16 nodes. It also found two object gaps sharing one
fronted NP at 14. A 20-node search combining object sharing with inversion
timed out after 45 seconds. Fixing the primary structure gave a solution
in 2.126 seconds. The auxiliary binds one Head gap and the fronted NP
binds two Obj gaps in different coordinates. The primary tree has an
asyndetic coordination. These are exact-size feasibility checks. No
minimum or lexical acceptability is claimed.

## Reproduction

Use Python 3.10+, Java 21 and the pinned Alloy distribution. Run from the
repository root with a fresh output directory. The recorded runs used
Glucose on macOS arm64. The scripts also accept SAT4J where indicated.

```sh
python3 -B alloy/bounds.py /tmp/scopes/baseline
python3 -B alloy/projection.py /tmp/scopes/paths
python3 -B alloy/links.py /tmp/scopes/links
python3 -B alloy/scopes.py /tmp/scopes
python3 -B -m unittest discover -s alloy -p 'test_*.py'
```

Open `/tmp/scopes/index.html` to compare the timings and expand the
indexed trees. Raw JSON files retain solver and model hashes, query
predicates and decoded witnesses. The first command accepts `--jobs`,
`--seconds`, `--start`, `--max` and `--solver`. The third accepts
`--solver`. A finished search stops after the first witness in each
series. Each control in the last group is a separate one-size search.

## Two-hour retries and the proof

The [second log](timings-2h.tsv) preserves the retries separately from
the original budgets. The model revision was 33950c7. All three direct
paired searches finished with no witness at every exact size from 13
through 19. All three timed out at 20. The multiple-chain pathHost
search completed at 16–20 without an alternative. The unrestricted
combined inversion and object-sharing query found a tree at 20.

[Lean](../Manual/FusionPaths.lean) proves uniqueness of both the host
and hence its role in the path abstraction without a size limit, given
fixed host kinds. Two assignments must agree at every compulsory slot
because the slot identifies its endpoint. Everywhere else they must
choose the unique NP at the top of the same path. Allow the higher
Nom to stay unary and the three-level example admits either choice.

The abstraction assumes the fused endpoints are known. It cannot decide
whether an ordinary Head was once fused. Translating a source tree into
these paths, in particular equating eligible Nom hosts with compulsory
slots, remains a separate obligation. The proof neither settles the
20-node solver runs nor imposes expanded branching on FHT.

The stronger lemma `expanded_unique` takes a count of the other
integrated primary daughters at each higher Nom. Requiring exactly
two daughters after restoration derives the slot obligations and proves
equality of the role bits as well as the attachment assignments.
