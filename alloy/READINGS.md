# Can two analyses have the same §5.1 output?

The paired search uses [the shared model](SHARED.md) twice on the same
ordered primary tree. Each copy assigns its own functions and second
parents. Erasure maps Det-Head and Mod-Head to Head and keeps all other
functions. The search compares the resulting labeled trees directly.
It does not invoke a decoder to decide whether two inputs collide.

Run from the repository root with Python 3.10+ and Java 21.

```sh
python3 -B alloy/readings.py /tmp/paired
python3 -B -m unittest discover -s alloy -p 'test_*.py'
```

The first command needs a fresh directory. It records the predicates,
bounds, model and Alloy hashes and the two assignments in `readings.json`.
The regression suite uses a smaller bound for the paired checks.

## Domain and results

The driver duplicates the declarations and predicates of `shared.als`
while sharing node categories, parents and sibling order. It broadens
the original label candidates under Nom. A DP, PP or NP can take either
fused function. An AdjP or a unary VP headed by V can take Mod-Head.
The VP analysis assumes a participle. There is no automatic lexical
test for participles, genitives or semantic licensing. Fused coordination
itself, competing ordinary readings of these same phrasal heads,
nonlocal gaps and arbitrary CGELBank trees remain outside the comparison.
Coordination can still occur elsewhere, including inside a DP.
The original 11 rule groups apply to both copies unless a test explicitly
relaxes one. The model tests structure conditional on the input decisions.

The run made 135 exact-size queries across 18 questions. Each search began
at one node and stopped at the first solution or 12 nodes.

| Question | Smallest example |
| --- | ---: |
| Distinct primary labels, same erased tree | None through 12 |
| Same primary labels, different second parents | None through 12 |
| Distinct labels after dropping the layer rule in both copies | 5 |
| Distinct second parents after dropping that rule in both copies | 6 |
| DP where the determiner heuristic disagrees with an available structural analysis | 5 |
| DP as Mod-Head with an overt determiner | 7 |
| Same attachment available as Mod or Supplement | 4 |
| Flat VP containing a verb, NP object and adverbial Supplement | 7 |
| Same flat frame with an integrated Mod | None through 12 |
| Integrated Mod with a separate VP level | 8 |
| Flat integrated Mod with the VP-level rule dropped | 7 |

### Why decoder errors and collisions differ

The five-node tree has NP above two Nom layers above DP above D.
With Mod-Head, the restored modifier occupies the outer Nom. With
Det-Head, the restored determiner attaches to the NP, leaving a unary
Head Nom under Nom. The latter assignment fails the layer condition.
Dropping that condition admits both. The analogous six-node control
has three Nom layers and a fused AdjP with two possible modifier hosts.

The §5.1 heuristic assigns Det-Head to the five-node DP because there
is no overt determiner. It therefore disagrees with the surviving
structural analysis. The model has no evidence that the Mod-Head
reading is linguistically licensed in this context. The extra
`detReading` premise makes the overt determiner decisive for DP, PP and
NP. The `two_labels_fixed` query imposes it on the first analysis while
leaving the rival structurally constrained. No claim of universal
injectivity follows from these searches.

### Why the adverbial reading matters

Fix a verb, its NP object and a following AdvP. With commentary as the
supplied reading, the Supplement is excluded from the count of core
daughters. With manner as the reading, the integrated Mod must combine
with a VP already containing the object. The model predicts a different
number of levels even when the words and their order are fixed. Assigning
the reading remains an analyst decision.

## Independent converter replay

Supply a local directory containing `fusion_standard.py` and one or both
kinds of dataset. Section 6.1 superlative reanalysis is disabled.

```sh
python3 -B alloy/roundtrip.py "$CONVERTER" \
  --cgel "$CGEL/datasets/ewt.cgel" "$CGEL/datasets/twitter.cgel"
python3 -B alloy/roundtrip.py "$CONVERTER" --fht "$BANK" \
  --challenges /tmp/host-cases > /tmp/replay.json
./Manual/check.sh --audit /tmp/host-cases/*.cgel
```

The challenge directory contains source data. Keep it local. Its file
prefix is the zero-based block number. JSON paths use zero-based daughter
indices. Each case pairs the original with the derived CGELBank view.
The host check follows [Manual/Graph.lean](../Manual/Graph.lean).
Starting at the immediate Nom parent, follow Head edges through Nom.
A restored Mod needs a higher Nom and a restored Det needs an NP.
Finding a candidate leaves occupancy and other conditions to be checked.
A batch containing rejected records will exit with status 1.

The two public files at [d0a2c2d](https://github.com/nert-nlp/cgel/tree/d0a2c2d8c522b23d5aa879fc9cb94948f4285b2c)
contained 52 compound labels in 42 of 165 records. All original records
were recovered exactly, including 33 labels in EWT and 19 in Twitter.
The converter SHA-256 was
`201374db676275a1359cc87669fecb3bcd0434cefeb84f65751cfa28a782c3f8`.
The reverse experiment starts with FHT and checks whether erasing the
derived labels recovers that FHT input. It cannot establish historical
label recovery. An exact round trip in this direction can coexist with
a missing second parent in the intermediate graph.

The [extended runs](BOUNDS.md#two-hour-retries-and-the-proof) take the
three paired questions through 19 nodes. The round-trip check reports
two further conditional counts for Mod-Head with at least one higher
Nom. `expanded_all_hosts_occupied` means every candidate already has
another integrated daughter. `expanded_multiple_required_slots` means
more than one higher Nom would require the same endpoint under the
no-unary and binary tests. Neither count is an FHT violation. A single
available slot is only a local test, with no guarantee of a valid graph.
