module structures
open util/ordering[Node] as ord

abstract sig Cat {}
one sig KClause, KVP, KV, KVaux, KNP, KNom, KN, KPP, KP, KAdvP, KAdv,
        KAdjP, KAdj, KGap, KCoordination, KCoordinator, KDP,
        KUnit, KTens, KScale extends Cat {}
abstract sig Role {}
one sig RHead, RSubj, RObj, RObj_ind, RObj_dir, RMod, RComp, RSupplement,
        RCoordinate, RMarker, RPrenucleus, RPredComp extends Role {}
one sig X {}
sig Node { kind: one Cat, up: lone Node, role: lone Role, idx: lone X }
fun root: one Node { ord/first }
fun kids[p: Node]: set Node { p.~up }

// Breadth-first numbering leaves surface order unspecified.
// Outside coordination a role occurs at most once in these frames.
pred shape[p: Node, edges: Role -> Cat] {
    kids[p].role = edges.Cat
    all n: kids[p] | n.kind in n.role.edges
}
fact Trees {
    no root.up
    no root.role
    all n: Node-root | one n.up and one n.role and n.up in ord/prevs[n]
    all n: Node-root-ord/last | ord/lte[n.up, (ord/next[n]).up]
    all p: Node, r: Role-RCoordinate | lone (kids[p] & role.r)
    no kids[kind.(KV+KVaux+KN+KP+KAdv+KAdj+KGap+KCoordinator+KUnit+KTens+KScale)]
    all p: kind.KNP | shape[p, RHead->KNom]
    all p: kind.KNom | shape[p, RHead->KN]
    all p: kind.KAdvP | shape[p, RHead->KAdv]
    all p: kind.KAdjP | shape[p, RHead->KAdj]
}

// §3.1.4(2), cf. (13). A lower VP may contain an object.
pred projections {
    no idx
    root.kind = KVP
    all p: kind.KVP |
        shape[p, RHead->KV] or shape[p, RHead->KV + RObj->KNP] or
        (p = root and shape[p, RMod->KAdvP + RHead->KVP])
}
fun lower: set Node { kind.KVP & role.RHead }
pred literal { projections and no lower }
pred unaryOnly { projections and all p: lower | some (kids[p] & role.RObj) }

// §3.1.3 (15) and §3.1.4(6)
pred paths {
    no idx
    root.kind = KPP
    all p: kind.KPP | shape[p, RHead->KP + RObj->KNP] or
        (p = root and shape[p, RHead->KP + RObj->KNP + RComp->KPP])
}
pred binaryPP { paths and no role.RComp }

// §3.1.4(3), with no intervening modifier
pred objects {
    no idx
    root.kind = KVP
    shape[root, RHead->KV + RObj_ind->KNP + RObj_dir->KNP] or
        shape[root, RHead->KVP + RObj_dir->KNP]
    all p: lower | shape[p, RHead->KV + RObj_ind->KNP]
}
pred together { objects and (role.RObj_dir).up = (role.RObj_ind).up }

pred clauses {
    no idx
    root.kind = KClause
    shape[root, RSubj->KNP + RHead->KVP] or
        shape[root, RSubj->KNP + RHead->KVP + RSupplement->KAdvP]
    all p: kind.KVP | shape[p, RHead->KV]
}
pred binary[ns: set Node] { no disj a,b,c: ns | a.up = b.up and b.up = c.up }
pred countAll { clauses and binary[Node] }
pred countCore { clauses and binary[Node - role.RSupplement] }

// §§2.2.1, 4.1, 4.3. One head gap and one available index.
// The subject NP is the only possible competing overt bearer here.
pred question {
    root.kind = KClause
    shape[root, RPrenucleus->KVaux + RHead->KClause] or
        shape[root, RPrenucleus->KVP + RHead->KClause]
    all p: kind.KClause-root | shape[p, RSubj->KNP + RHead->KVP]
    all p: kind.KVP | (p.role = RPrenucleus and shape[p, RHead->KVaux]) or
        (p.role = RHead and shape[p, RHead->KGap + RPredComp->KAdjP])
    role.RPrenucleus + kind.KGap in idx.X
    idx.X in role.RPrenucleus + kind.KGap + role.RSubj
}
pred uniqueAnchor { question and one (idx.X - kind.KGap) }
pred bareAux { question and (role.RPrenucleus).kind = KVaux }
pred inversion { uniqueAnchor and bareAux }

// §5.2.2. Hold the right coordinate fixed while testing the first.
pred pair[a,b: Node] {
    no idx
    root.kind = KCoordination
    kids[root] = a+b
    a.role = RCoordinate
    b.role = RCoordinate
}
pred verbs {
    some disj a,b: Node | {
        pair[a,b]
        a.kind in KV + KVP
        b.kind = KVP
        shape[b, RMarker->KCoordinator + RHead->KVP]
        all p: kind.KVP-b | shape[p, RHead->KV]
    }
}
pred projected { verbs and (role.RCoordinate).kind in KVP }

// §2.4.4. Contrast an additive magnitude with an incorrect split of 21.
// Unit, Tens and Scale are lexical classes, all exported as D.
pred numbers {
    some disj a,b: Node | {
        pair[a,b]
        (a+b).kind in KDP
        shape[b, RHead->KUnit]
        shape[a, RHead->KTens] or shape[a, RMod->KDP + RHead->KScale]
        all p: kind.KDP - a - b | shape[p, RHead->KUnit]
    }
}
pred magnitude { numbers and some kind.KScale }
