module revisions
open util/ordering[Node] as ord

// Ordered binary fragment. Each nonterminal has a Head, optionally
// accompanied by one dependent. Compound labels decorate Head edges.
sig Node { kind: one Cat, h, side: lone Node }
abstract sig Cat {}
one sig KClause, KVP, KNP, KNom, KAdjP, KAdvP, KDP, KV, KVaux, KN, KAdj, KAdv, KD, KCoordinator, KSdr, KGap extends Cat {}
fun Clause: set Node { kind.KClause }
fun VP: set Node { kind.KVP }
fun NP: set Node { kind.KNP }
fun Nom: set Node { kind.KNom }
fun AdjP: set Node { kind.KAdjP }
fun AdvP: set Node { kind.KAdvP }
fun DP: set Node { kind.KDP }
fun V: set Node { kind.KV }
fun Vaux: set Node { kind.KVaux }
fun N: set Node { kind.KN }
fun Adj: set Node { kind.KAdj }
fun Adv: set Node { kind.KAdv }
fun D: set Node { kind.KD }
fun Coordinator: set Node { kind.KCoordinator }
fun Sdr: set Node { kind.KSdr }
fun Gap: set Node { kind.KGap }
abstract sig Labels { mh, dh: lone Node }
one sig A, B extends Labels {}

fun edges: Node -> Node { h + side }
fun root: set Node { Node - Node.edges }
fact Primary {
  // Any tree admits a head-first preorder numbering. This order
  // breaks solver symmetries and does not specify surface precedence.
  root = ord/first
  all n: Node | {
    some n.h implies n.h = n.(ord/next)
    some n.side implies n.side = ord/max[n.h.*edges].(ord/next)
  }
  one root
  Node = root.*edges
  all n: Node | lone n.~edges and no n & n.^edges and no n.h & n.side
  all n: Clause + VP + NP + Nom + AdjP + AdvP + DP | one n.h
  no (V + Vaux + N + Adj + Adv + D + Coordinator + Sdr + Gap).edges
  no (AdjP + AdvP + DP).side
  AdjP.h in Adj
  AdvP.h in Adv
  DP.h in D
  all l: Labels | l.mh in Nom.h & (Nom + AdjP) and l.dh in Nom.h & DP
}

pred plain { no Labels.mh + Labels.dh }

// §§2.2.1, 5.4.2. Intransitive clause with a single subject.
pred subjectBefore {
  plain
  root in Clause
  Clause.h in VP
  all c: Clause | one c.side
  Clause.side in NP + Coordinator + Sdr
  VP.h in V
  NP.h in Nom
  Nom.h in N
  no (VP + NP + Nom).side
}
pred subjectAfter { subjectBefore and Clause.side in NP }
pred coordinatorSubject { subjectBefore and Clause.side in Coordinator }

// §§3.2.4, 6.1.1. The local unary pair shares the ending to.
// Higher VP layers can only be added with a modifier.
pred toAfter {
  plain
  root in Clause
  no Clause.side
  Clause.h in VP
  VP.h in VP + Sdr
  VP.side in AdvP
  all v: VP | {
    v.h in Sdr implies no v.side and some v.~h & VP
    v.h in VP implies (no v.side iff v.h.h in Sdr)
  }
}
pred toBefore { toAfter and Clause.h.h.h in Sdr }

// §§4.2–3. One overt index, one matching gap. The fronted item
// and its domain are sisters. Two witness types may describe one link.
pred fronting {
  plain
  root in Clause
  one root.side
  root.side in Vaux + NP
  root.h in Clause
  one root.h.side
  root.h.side in NP
  root.h.h in VP
  root.side in Vaux implies {
    VP.h in Gap
    one VP.side
    VP.side in AdjP
  } else {
    VP.h in V
    one VP.side
    VP.side in Gap
  }
  no (NP + Nom).side
  NP.h in Nom
  Nom.h in N
}
pred preposed { fronting }
pred auxiliary { fronting and root.side in Vaux }
pred overlap { preposed and auxiliary }
pred preposedExclusive { preposed and not auxiliary }

// §§3.2.1–2. One nominal chain with adjectival modifiers.
// At most one fused modifier and one fused determiner per analysis.
pred nominal {
  root in NP
  NP.h in Nom
  NP.side in DP
  Nom.side in AdjP
  Nom.h in Nom + AdjP + N + DP
}
pred projection[l: Labels] {
  nominal
  Nom.h & AdjP in l.mh
  Nom.h & DP = l.dh
  some l.dh implies no NP.side
  all n: Nom | n.h in (Nom & l.mh) implies some n.side
  some l.mh implies some l.mh.~h.~h & Nom
}
// An otherwise unary Head:Nom under Nom requires a restored edge.
// Mod-Head is itself a compound edge, not a unary plain Head.
fun vacant[l: Labels]: set Node {
  { n: Nom | no n.side and n.h in Nom - l.mh }
}
pred binary[l: Labels] {
  projection[l]
  no l.mh implies no vacant[l]
  some l.mh implies {
    one vacant[l]
    vacant[l] in l.mh.~h.^(~h)
  }
}
pred categories[l: Labels] { l.mh in AdjP and l.dh in DP }
pred different { A.mh != B.mh or A.dh != B.dh }
// Shared edges and categories implement §5.1 erasure by construction.
// The two trees differ only in the analysis-specific labels.
pred collision { binary[A] and binary[B] and different }
pred restrictedCollision { collision and categories[A] and categories[B] }
pred restrictedPair { binary[A] and binary[B] and categories[A] and categories[B] }

// One modifier-head. Compare a grandparent drawing convention allowing
// an occupied host with the expanded binary interpretation.
pred drawn {
  projection[A]
  categories[A]
  some A.mh
  no A.dh + B.mh + B.dh
  vacant[A] in A.mh.~h.~h
}
pred strict {
  binary[A]
  categories[A]
  some A.mh
  no A.dh + B.mh + B.dh
}
pred withDet { some NP.side }
pred drawingWithDet { drawn and withDet }
pred binaryWithDet { strict and withDet }

// Controls keep the comparison meaningful when a side has no hits.
pred activePair { restrictedPair and some A.mh and withDet }
// In this prefix-only fragment the first-daughter test at cgel.py:1099
// excludes a sister preceding a fused head. Keep it separate from arity.
pred firstFused { no (A.mh + A.dh).~h.side }
pred ordered { binaryWithDet and firstFused }
pred jointModified { drawingWithDet and ordered and some Nom.side }
