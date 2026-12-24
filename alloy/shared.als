module shared
open util/ordering[Node] as ord

abstract sig Cat {}
one sig KClause, KVP, KNP, KNom, KPP, KDP, KAdjP, KAdvP, KCoordination,
        KV, KV_aux, KN, KN_pro, KP, KD, KAdj, KAdv, KCoordinator, KGAP extends Cat {}
abstract sig Role {}
one sig RHead, RDet_Head, RMod_Head, RSubj, RObj, RObj_dir, RObj_ind, RPredComp,
        RComp, RMod, RDet, RMarker, RCoordinate, RSupplement, RPrenucleus,
        RExtraposedObj extends Role {}
sig Node { kind: one Cat, role: lone Role, up: lone Node, host: lone Node }
fun root: one Node { ord/first }
fun kids[p: set Node]: set Node { p.~up }
fun core[p: set Node]: set Node { kids[p] - role.RSupplement }
fun heads: set Node { role.(RHead + RDet_Head + RMod_Head) }
fun fused: set Node { role.(RDet_Head + RMod_Head) }
fun coord: set Node { kind.KCoordination }
fun leaves: set Node { kind.(KV+KV_aux+KN+KN_pro+KP+KD+KAdj+KAdv+KCoordinator+KGAP) }
fun phrases: set Node { Node - leaves - coord }
fun earlier[n: Node]: set Node { kids[n.up] & ord/prevs[n] }
fun expanded[n: Node]: set Node { core[n] + n.~host }

// Number by breadth first traversal, left to right within each family.
// The search space contains ordered trees, not fixed construction templates.
fact Primary {
    no root.up
    no root.role
    root in phrases + coord
    all n: Node-root | one n.up and one n.role and n.up in ord/prevs[n]
    all n: Node-root-ord/last | ord/lte[n.up, (ord/next[n]).up]
    no kids[leaves]
    all n: phrases + coord | some kids[n]
    no (Node-fused).host
    all n: fused | n.host in n.up.^up
    lone kind.KGAP
    lone role.RPrenucleus
    // Only the local inversion dependency is represented.
    some kind.KGAP iff some role.RPrenucleus
    all n: role.RPrenucleus | n.up.kind = KClause and n.kind in KV_aux + KVP
    all n: kind.KGAP | n.up.kind = KVP and n.role = RHead
    all n: role.RMarker | n.kind = KCoordinator
    all n: kind.KCoordinator | n.role = RMarker
    all n: role.RSupplement | n in phrases + coord and n.kind != KNom
    all n: role.RMod | n.kind in KNom+KNP+KPP+KAdvP+KAdjP+KDP+KClause+KCoordination
    all n: role.RComp | n.kind in KClause+KPP+KVP+KCoordination
    all n: role.RPredComp | n.kind in KNP+KAdjP+KPP+KCoordination
    all n: role.(RObj+RObj_dir+RObj_ind+RSubj) | n.kind in KNP+KCoordination
    all n: role.RExtraposedObj | n.kind = KClause
    all n: role.RDet | n.kind in KDP+KNP
    all n: fused | n.up.kind = KNom
    all n: role.RDet_Head | n.kind = KDP
    all n: role.RMod_Head | n.kind = KAdjP
    all p: Node, r: RSubj+RDet+RObj+RObj_dir+RObj_ind+RPredComp+RMarker+RExtraposedObj |
        lone (kids[p] & role.r)
}

// Each named test is switchable. The fixed vocabulary above limits the
// question, including a single index, local gaps and two nominal fusions.
pred headed {
    all p: phrases | one (kids[p] & heads)
    no kids[coord] & heads
}
pred projection {
    all n: role.RHead | n.kind = KCoordination or n.up.kind = n.kind or
        n.up.kind->n.kind in KClause->KVP + KVP->(KV+KV_aux+KGAP) +
          KNP->KNom + KNom->(KN+KN_pro) + KDP->KD + KPP->KP + KAdjP->KAdj + KAdvP->KAdv
}
pred valency {
    all n: coord & role.(RObj+RObj_dir+RObj_ind+RSubj) | core[n] in kind.KNP
    (role.RSubj).up in kind.KClause
    (role.RDet).up in kind.KNP
    (role.RObj).up in kind.(KVP+KPP)
    (role.(RObj_dir+RObj_ind+RPredComp+RExtraposedObj)).up in kind.KVP
    (role.RComp).up in kind.(KVP+KPP+KNom+KAdjP+KAdvP)
    // NP admits modifiers. Lexical licensing is outside this structural test.
}
pred coordinates {
    all p: coord | {
        core[p] in role.RCoordinate
        some disj l,r: core[p] | l != r
    }
    (role.RCoordinate).up in coord
    role.RCoordinate in phrases
    all p: coord | one (core[p]).kind
    all p: coord & role.RHead | (core[p]).kind = p.up.kind or
        p.up.kind->(core[p]).kind in KClause->KVP + KNP->KNom
    (role.RMarker).up in role.RCoordinate
    all m: role.RMarker | no earlier[m]
}
pred fusion {
    all n: fused | {
        one n.host
        n.host in kind.KNP iff n.role = RDet_Head
        n.host in kind.(KNom+KNP)
        all p: n.up.*up & n.host.^~up | p.kind = KNom and p.role = RHead
        n.role = RDet_Head implies no (kids[n.host] & role.RDet)
    }
}
pred precedence {
    all n: fused | no earlier[n]
    allowLateFusion
}
// The ordinary determiner test ignores supplements (cgel.py:1097).
pred allowLateFusion {
    all n: role.RDet + role.RPrenucleus | no (earlier[n] - role.RSupplement)
    all n: role.(RObj+RObj_dir+RObj_ind+RPredComp+RComp+RExtraposedObj) |
        some (earlier[n] & heads)
    all n: role.RSubj | no (earlier[n] & heads)
}
pred layers {
    all p: phrases | (one expanded[p] and some (core[p] & role.RHead))
        implies p.kind != (core[p]).kind
    all n: leaves & role.RHead | (n.up.role = RHead and n.up.up.role != RCoordinate
        and one core[n.up]) implies n.up.kind != n.up.up.kind
}
pred binary[n: Node] { no disj a,b,c: expanded[n] | a != b and b != c }
pred doublePP[n: Node] {
    n.kind = KPP
    one (core[n] & role.RComp & kind.KPP)
    one (core[n] & role.RObj & kind.KNP)
    some (earlier[core[n] & role.RComp] & role.RObj)
    one (core[n] & role.RHead & kind.KP)
    core[n] in role.(RComp+RObj+RHead)
    one (core[n] & role.RComp)
}
pred branching { all p: phrases-kind.KVP | binary[p] or doublePP[p] }
pred vpLevels {
    all p: kind.KVP | {
        some (core[p] & role.(RMod+RExtraposedObj+RMarker)) implies binary[p]
        some (core[p] & role.RExtraposedObj) implies some (core[p] & role.RHead & kind.KVP)
        let cs = role.(RObj+RObj_ind+RObj_dir+RComp+RPredComp) |
          some (core[p] & cs) implies no (core[core[p] & heads & kind.KVP] & cs)
    }
}
pred objects {
    (role.RObj_dir).up = (role.RObj_ind).up
    no (role.RObj_dir).up & (role.RObj).up
}
pred dependency {
    all n: role.RPrenucleus | {
        n.kind = KV_aux
        some c: kids[n.up] & role.RHead & kind.KClause |
            some (kids[c] & role.RSubj) and (kind.KGAP).up in kids[c] & role.RHead
    }
}

// Examples of replacement rules. Keep the common background unchanged.
pred strictBinary { all p: phrases-kind.KVP | binary[p] }
pred literalLayers {
    layers
    all n: leaves & role.RHead | (n.up.role = RHead and n.up.up.role != RCoordinate)
        implies n.up.kind != n.up.up.kind
}
pred firstCore {
    allowLateFusion
    all n: fused | no (earlier[n] - role.RSupplement)
}
