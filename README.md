# CGELBank annotation checks in Lean

This optional companion to the [CGELBank Annotation Manual v1.2](https://arxiv.org/abs/2305.17347v3)
makes structural rules executable and records which decisions require an annotator.
The Python validator and the treebank work without Lean.

> **Maintenance mode · Research use**
>
> This repository preserves the proofs, examples and executable checks for
> the v1.2 manual. Maintenance focuses on reproducible defects, compatibility
> and corrections to the documentation. There is no goal of encoding every
> section of the manual.
>
> A certificate checks the conditions encoded here. It cannot establish that
> an analysis is linguistically correct. Codex generated much of the Lean
> implementation. The mapping from the manual to the code needs linguistic review.
> The fusion results below concern a fixed input and explicit assumptions
> about its structure.

## Inversion and ellipsis

[Earlier checks](https://github.com/BrettRey/cgelbank-lean/commit/7877565b4f92f59188b95422bc5cf6ff27e142de)
could accept an inversion link to a gap in a dependent, including a supplement
or embedded complement. They could also accept that link as a hollow clause
dependency. If you relied on those checks, rerun the affected examples with
[the corrected rules](https://github.com/BrettRey/cgelbank-lean/commit/e8a143acdfdc9905779b4e50c2285a6272add6f0).

The following choices interpret §§4.3 and 6.1.1 for this checker. They
remain open to linguistic review.

* In *Can you go?*, follow Head edges through clause and VP layers to
  the indexed Head gap in a VP. A gap in a dependent cannot supply that
  link. In *Can Kim stay and Pat go?*, a shared auxiliary needs one such
  gap per clause coordinate. This test covers a single coordination level.
* In *Can you?*, retain the VP over the gap. Assign `sai` to the outer
  clause and `strandedAux` to that VP. The gap represents inversion.
  The annotator decides whether the missing complement is understood.
* A certificate requires an `auxiliary` witness for the inverted auxiliary.
  The general preposing relation can still describe the same endpoints.
  A hollow reading cannot use this auxiliary as its antecedent.

The [Lean regressions](Manual/RegressionTests.lean) check paths and
[certificate tests](Manual/ManualTests.lean) hold the source units fixed.
The [Alloy fragment](alloy/inversion.als) checks abstract branch and witness
conditions at scope four. It assumes the Head paths have been identified.

## Run the checks

With Lean 4.28.0 installed (see `lean-toolchain`), run these commands from the repository root.
The scripts use a POSIX shell, awk, Lean and its standard library. They build in a temporary directory.

```sh
./Manual/check.sh
./Manual/check.sh --audit Manual/fixtures/figure-b1.cgel
```

The first command checks the proofs, examples, negative controls and references
in the [section index](Manual/coverage.tsv). The second prints diagnostics for a raw tree.
Paths start at zero and include every child. Exit 1 indicates an input or structural
failure, 2 indicates unresolved sharing in the absence of a failure, and 0 can still
include review items. The raw audit leaves linguistic readings unassessed.

[Axioms](Manual/Axioms.lean) checks theorem dependencies in the imported manual
modules. The build rejects axioms outside `propext`, `Classical.choice` and
`Quot.sound`. The executable tests and the parser also run as programs.
[Regression tests](Manual/RegressionTests.lean) cover punctuation on insertions,
modified currency phrases, argument categories, gap witnesses, stranded *to*
and fronted cleft foci.

## Testing proposed revisions

The optional [Alloy comparison tool](alloy/README.md) finds the smallest
trees that distinguish two rules in a bounded fragment. Its worked examples
include four attachments for *the living dead*. Run `python3 -B alloy/compare.py`
for the comparisons. The Lean checks run independently of Alloy.

## Reading the section index

The status describes how the listed checks run. Each row's scope gives the
part of the section modeled and any additional assumptions.

| Status | When the check applies |
| --- | --- |
| enforced | Every certified record must satisfy the modeled structural condition, including any required evidence. |
| reading | The analyst selects a reading or invokes a separate test. An ordinary decision can leave the construction untested. |
| mixed | Automatic conditions cover part of the section. Other checks need a reading or indicate a possible issue for review. |
| document | File validation or certification checks headers, text or external reference data. |
| advisory | The diagnostic reports a cue for the annotator. |
| inventory, judgment, context, index | Label definitions, human choices, background or navigation. |

The build checks the index format and resolves the Lean names. A reviewer still
has to compare the definitions with the manual. For example, the numeral
equivalence proof relates two definitions. The separate tests for *twenty-one*
exercise the manual's requirement that numbers up to 99 form single lexemes.

## Examples for review

* **Inversion.** The fixture preserves the VP above *is* in Figure B.1.
  Look for `printedVP` at path `[0]`. The diagnostic is advisory in the raw audit.
  [The full test](Manual/ManualTests.lean) checks the alternative in Figure B.2
  against §§2.2.1 and 4.3. It puts the index on the bare auxiliary and preserves
  both fusion links.
* **Fusion.** [SharingTests](Manual/SharingTests.lean) restores the determiner
  branch across two Nom levels in (20). [Sharing](Manual/Sharing.lean) assumes
  that restored edges count towards branching limits. Under that assumption
  a shared modifier cannot join a Nom already containing a Head and a Mod.
  `Sharing.infer_iff` characterizes success as a unique valid assignment among
  the candidates from [Graph](Manual/Graph.lean). [Spine.reconstruct](Manual/Unique.lean)
  proves that every record passing `recordOK` has exactly one valid fusion
  graph, even when an analyst supplied the links. This result depends on
  counting restored edges towards the binary limit. It concerns a fixed
  primary tree and makes no uniqueness claim about the analysis of a string.
* **Independent checks.** [Independence](Manual/Independence.lean) gives
  ten inputs, each failing exactly one of the ten blocks in `recordOK`.
  Within the sharing block, validity already implies the depth check.
  Lean checks all ten witnesses by kernel reduction.
* **Projection.** [CrossTests](Manual/CrossTests.lean) checks visible structure
  in 63 examples across chapters 3–5. Triangles stand for omitted interiors.
  Separate examples check the unary VP coordinates in Appendix A and reject
  an NP heading a VP even when the noun itself projects correctly.

## What a certificate establishes

[Readings](Manual/Readings.lean) defines the analyses an annotator can supply.
[FileAudit](Manual/FileAudit.lean) requires decisions at every position, evidence
for words and gaps, and acknowledgment of local review items. An ordinary reading
asserts that no special construction applies. Correct identification of readings,
lexical senses and attachment possibilities remains the annotator's responsibility.
A bare PP label cannot settle whether its preposition is stranded. A direct
dependent gap in a plain PP now prompts review. Each gap in a certified record
needs a specific dependency witness. `otherAntecedent` can locate endpoints
for inspection but cannot discharge that requirement.

For the question *Which was it – [she put it in –]?* (§4.1), the contextual
cleft reading follows both gaps to the same overt prenucleus. The local
predicate assumes an overt focus. For stranded *to*, the checker allows
higher VPs along the Head path to a clause while keeping the local sharing
site fixed. This last condition is an interpretation of the example.

[Source](Manual/Source.lean) also requires independent reference text and normalized
units. Given a successful check, `Source.certificate` proves that the output parses
back to the same typed records. The writer performs that comparison before
returning success. This guarantee allows the writer to reject an input and
does not promise byte-for-byte reproduction. The proofs concern the encoded rules. The correspondence
between those rules and the manual is open to linguistic review.

## Source

This standalone companion began as [CGELBank PR #155](https://github.com/nert-nlp/cgel/pull/155).
The initial Lean files match [the proposal at 05e1916](https://github.com/nert-nlp/cgel/tree/05e19165f1b6bc97b421a381cadf1f6ad78a0c7e/lean).
The [CGELBank repository](https://github.com/nert-nlp/cgel) maintains the data and Python validator.

[Manual change checks](alloy/README.md#when-changing-a-manual-rule) include
a [proof for nominal paths](Manual/FusionPaths.lean). This result starts
with known fused endpoints and derives their hosts. The fixed-label
record theorem and this path theorem have different inputs.
