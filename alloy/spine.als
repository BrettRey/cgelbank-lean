module spine
open util/ordering[Node] as ord

// Necessary conditions on the nominal head paths of a collision.
// Retain arbitrary many disjoint chains, including isolated padding nodes.
abstract sig Kind {}
one sig Nom, NP, Other extends Kind {}
sig Node {
    kind: one Kind,
    down: lone Node,
    tip: lone Node,
    a,b: lone Node
}
one sig Sets { active, vacant: set Node }
fun fused: set Node { Sets.active }
fun slots: set Node { Sets.vacant }
fun noms: set Node { kind.Nom }
fun nps: set Node { kind.NP }
fact Paths {
    fused in kind.Other
    down in ((nps+noms)->noms + noms->fused)
    all n: Node | {
        lone n.~down
        n.down in ord/nexts[n]
        n in fused implies n.tip = n
        n not in fused implies n.tip = n.down.tip
    }
    slots in noms & down.noms
}
// Both assignments restore exactly one role per fused node. A higher
// Nom supplies Mod and the NP at the top of the chain supplies Det.
pred assignment[r: Node -> Node] {
    r in ~tip
    r.Node = fused
    Node.r in slots + nps
}
pred filled[r: Node -> Node] { slots in Node.r }
pred change { a != b }
pred collision { a.noms != b.noms }
pred baseline { assignment[a] and assignment[b] }
pred valid { baseline and filled[a] and filled[b] }
