// Multiple indices. The overt node identifies the index, so renaming
// x and y cannot manufacture a different analysis.
fun gaps: set Node { kind.KGAP }
fun fronts: set Node { role.RPrenucleus }
fact Indices {
    no (Node-gaps).anchor
    all g: gaps | one g.anchor
    gaps.anchor = fronts
    all a: fronts | a.up.kind = KClause and a.kind in KV_aux+KNP+KAdjP
    all g: gaps | g.up.kind = KVP and g.role in RHead+RObj+RPredComp
}

pred typed {
    all g: gaps | g.role->g.anchor.kind in
        RHead->KV_aux + RObj->KNP + RPredComp->(KNP+KAdjP)
}

// Fronted phrases bind inside their sister Head clause. An inverted
// auxiliary binds the head gap in the immediate subject-bearing clause.
pred domain {
    all g: gaps | some c: kids[g.anchor.up] & role.RHead & kind.KClause | {
        c in g.^up
        g.anchor.kind = KV_aux implies
            (some (kids[c] & role.RSubj) and g.up in kids[c] & role.RHead)
    }
}

// This fragment restricts shared indices to object gaps in coordinated
// VPs. The general index requirements themselves allow many gaps.
pred sharing {
    all a: fronts | let gs = a.~anchor |
      not lone gs implies {
        gs in role.RObj
        some p: coord | {
            core[p] = gs.up
            core[p] in role.RCoordinate & kind.KVP
            all v: core[p] | one (kids[v] & gs)
        }
      }
}
pred linked { typed and domain and sharing }

pred bothGaps {
    some v: kind.KVP | {
        core[v] in gaps
        some (core[v] & role.RHead)
        some (core[v] & role.RPredComp)
    }
}
pred twoInversions {
    root in coord
    some disj a,b: fronts & kind.KV_aux | a.up+b.up in core[root] and a.up != b.up
}
pred sharedObject { some a: fronts & kind.KNP | not lone a.~anchor }
pred mixed { some (fronts & kind.KV_aux) and sharedObject }
pred fullObjects {
    root.kind = KClause
    some (kids[root] & role.RSubj & kind.KNP)
    some v: kids[root] & role.RHead & kind.KVP |
        some (kids[v] & role.RObj_dir & coord) and some (kids[v] & role.RObj_ind & kind.KNP)
}
