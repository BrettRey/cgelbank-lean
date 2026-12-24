# Testing interacting CGELBank rules

[shared.als](shared.als) lets constructions occur inside one another in an
ordered primary tree. A nominal fusion can sit inside a coordinate, a VP
can contain an extraposed complement and a supplement, and an auxiliary
dependency can occur inside another clause. The first [14 comparisons](README.md)
remain separate regression tests with narrower vocabularies.

Use Python 3.10+ and Java 21 from the repository root. The driver uses
the same pinned Alloy 6.2.0 distribution as the original comparisons.
Choose fresh output directories.

```sh
python3 -B alloy/interact.py --out /tmp/shared
python3 -B alloy/test_shared.py
```

Open `/tmp/shared/index.html`. Each row shows a formula and one smallest
witness. Numbers identify nodes in breadth-first order. Indentation shows
primary edges. A second parent restores a Det or Mod edge. The sole index
pairs a Prenucleus with a head gap. No words are inferred.

## Testing a proposed revision

Keep the original predicate and add a replacement to a copy of the model.
For example, `strictBinary` removes the double-complement PP exception.
Run the same replacement on generated trees and on the local corpus.

```sh
python3 -B alloy/interact.py --model alloy/shared.als \
    --replace branching strictBinary --out /tmp/strict
```

* **Before** finds trees lost by the replacement. **After** finds trees gained.
  **Revised** checks that the resulting rules can still license a tree.
* **Omit** requires every other group and the negation of the named group.
  A witness establishes independence of that group in this model.
  It says nothing about the independence of each clause within the group.
* **Control** requires the named feature. **Mix** requires two features
  somewhere in one tree. **Joint** constrains how they attach.

The default run compares three replacements individually and includes
two additional tests separating a preceding supplement from a preceding
integrated daughter. It made 297 exact-size queries for 46 questions,
starting at one node and stopping at the first solution or at 12 nodes.
All 11 groups had isolating witnesses. All eight controls, nine mixtures
and six direct interactions had solutions.

| Group omitted | Minimum nodes | Group omitted | Minimum nodes |
| --- | ---: | --- | ---: |
| headed | 3 | projection | 2 |
| valency | 4 | coordinates | 2 |
| fusion | 3 | precedence | 4 |
| layers | 3 | branching | 6 |
| vpLevels | 5 | objects | 5 |
| dependency | 4 | | |

A coordination and two objects can occur together at 11 nodes. Requiring
the direct object itself to be a coordination raises the minimum to 12.
The VP and verb use two nodes, the indirect NP uses three, and the
coordination of two NPs uses seven. At 11 nodes the direct interaction
would have appeared empty.

## Corpus replay

For the reported run, `CGEL` points to a local checkout of
[nert-nlp/cgel at d0a2c2d](https://github.com/nert-nlp/cgel/tree/d0a2c2d8c522b23d5aa879fc9cb94948f4285b2c).
Install its Python dependency `pylatexenc` in the active environment.
Run with assertions enabled. Local results include source text and
identifiers. Keep them outside the repository.

```sh
python3 -B alloy/corpus.py "$CGEL" "$CGEL/datasets/ewt.cgel" \
    "$CGEL/datasets/twitter.cgel" --out /tmp/replay
python3 -B alloy/pairs.py /tmp/replay/corpus.json "$CGEL" \
    "$CGEL/datasets/ewt.cgel" "$CGEL/datasets/twitter.cgel" --out /tmp/replay/pairs
python3 -B alloy/review.py /tmp/replay/corpus.json
./Manual/check.sh --audit /tmp/replay/pairs/*.cgel
```

Open `/tmp/replay/index.html` to filter the challenges and compare files.
The Lean batch exits with status 1 when it detects failures. Compare each
edited record with its source. The JSON records input and model hashes,
node identifiers, local outcomes and full-sentence Python diagnostics by
status. Add the same `--model` and `--replace` options to `corpus.py` to
test a custom revision. The replay measures losses on admitted sources
and both directions on the generated edits. It cannot count newly
admissible sources outside the baseline.

### What was searched

All 100 EWT and 65 Twitter source trees passed the reference Python checks.
The shortest full tree had 12 nodes. We took complete subtrees through 11
nodes, omitting the incoming edge at each root. Of 4,633 nonterminal
positions, 1,490 exceeded the bound, 212 used unsupported vocabulary,
132 had unsupported links and 49 had an external fused edge. The remaining
2,750 occurrences represented 372 ordered shapes. Applying all groups
admitted 2,629 occurrences of 315 shapes. The 121 excluded occurrences
indicate limits or disagreements to inspect.

For each shape, Alloy enumerated the unchanged tree and changes to one
direct daughter's function. Order, categories and primary attachments
were fixed. The unchanged tree had to pass every group. A changed tree
had to satisfy the fixed background and fail at most one group under
some secondary attachment. The search retained a change as allowed
whenever any attachment passed. Multiple failure labels separated by
`+` denote alternative diagnoses on different graphs. Every retained
edit was applied to the original sentence, serialized, parsed again,
checked for identical word yield and evaluated with `cgel.py`.

### Results

| Replacement | Smallest loss | Smallest gain | Original subtree occurrences lost |
| --- | ---: | ---: | ---: |
| Strict binary limit outside VP, including PP | 7 | — | 0 |
| Apply §3.1.4(2) even to non-unary projections | 7 | — | 82 |
| Drop first-daughter precedence for fused labels | — | 6 | 0 |

The 82 occurrences span 46 sentences, with 58 occurrences in EWT and
24 in Twitter. Subtrees overlap and the same configuration can be counted
inside larger subtrees. Ancestors above the root are unavailable, including
possible coordination exceptions. These counts describe the local effect
of taking the wording literally. They do not identify 82 annotation errors.
The layer change also lost 46 generated edits. Neither other replacement
changed the status of the generated edits.

| Local result for a generated edit | Python silent | Python notice |
| --- | ---: | ---: |
| Admitted | 1,147 | 290 |
| Excluded | 48 | 2,332 |

All 3,817 edits were distinct by file, sentence, node and new role.
The 48 silent challenges included 23 failures of the parent/function
restrictions, seven of precedence and 18 of VP layering. In 20 edits the
subject NP of a Clause was relabeled Det. None of these counts is an
estimate of the number of errors in the original trees.

### Correction to the first replay

The original model prohibited Mod directly under NP. The two source
files contain 15 such modifiers, nine in EWT and six in Twitter. The
categories are AdvP (8), PP (2), DP (2), AdjP (2) and NP (1). The revised
model permits this attachment. Whether a particular expression licenses
it still requires linguistic assessment.

Matching the same sentence, node and replacement function across runs
accounted for all 3,147 original edits. All 190 Det-to-Mod challenges
under NP and one Supplement-to-Mod challenge now pass the model. This
accounts for the entire drop from 239 to 48 silent challenges. The wider
domain also admitted 12 more source subtree occurrences and generated
670 additional edits. No additional silent challenges appeared.

The raw Lean audit at `bd4005a` processed all 96 records in the 48
pairs. In 18 edits across 17 sentences, a Clause changed from Comp to
ExtraposedObj. All 18 acquired a branching diagnostic absent from their
source. The [Lean VP rule](../Manual/Branching.lean) requires an outer
level headed by VP for this function. This interpretation can be tested
independently of deciding whether extraposition is appropriate. Three
pairs, including two of the 18, also had matching token or subtoken
metadata failures on both sides. No source corpus was changed.

### Boundaries

The fixed background narrows lexical classes, category choices and role
multiplicities. Coordination here is homogeneous, with phrasal coordinates.
Fusion covers DP as Det-Head and AdjP as Mod-Head with an ancestor host.
There is one possible inversion index. Relative gaps, wider sharing,
nonce categories, full lexical restrictions, and decisions about readings
are outside the fragment. A generated tree is a structural witness, with
no claim that every word choice would be grammatical. The results establish
neither completeness of the manual nor equivalence of the validators.
