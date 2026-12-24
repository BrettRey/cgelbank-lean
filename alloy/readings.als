// Appended to shared.als by readings.py. Both analyses share categories,
// the ordered primary tree and the same lexical material at each leaf.
// Only functions and restored edges may differ.
fun erased[r: Node -> Role]: Node -> Role {
    let fs = r.(RDet_Head+RMod_Head) | ((Node-fs) <: r) + fs->RHead
}
pred sameOutput { erased[role] = erased[roleB] }
pred collision { sameOutput and role != roleB }
pred hostChoice { role = roleB and host != hostB }
pred contrast {
    some role.RDet_Head
    some role.RMod_Head
}
// Locate an overt determiner only on the NP reached by the Nom spine.
fun enclosing[n: Node]: set Node {
    { p: kind.KNP & n.^up | all q: n.^up & p.^~up | q.kind = KNom and q.role = RHead }
}
pred completeNP { all n: fused | one enclosing[n] }
pred detReading {
    all n: fused & kind.(KDP+KPP+KNP) |
        (n.role = RMod_Head iff some (kids[enclosing[n]] & role.RDet))
}
pred undeclared { completeNP and not detReading }
pred readBack {
    completeNP
    detReading
    all n: fused & kind.KVP | kids[n] in role.RHead
}
pred embedded { some fused and some coord }
pred auxiliary { some fused and some kind.KGAP }

// A designated adjunct role alternation. The same node is at the same
// position under the same parent in both analyses.
pred switch {
    some a: role.RMod & roleB.RSupplement |
        (Node-a) <: role = (Node-a) <: roleB
}

// Fix the intended contribution of a single, post-head adverbial.
// The VP has a verb and an NP object and no other primary daughters.
pred attachment {
    root.kind = KVP
    one (kids[root] & role.RObj)
    one (kids[root] & role.RHead & kind.KV)
    one (kids[root] & kind.KAdvP)
    kids[root] in role.(RHead+RObj) + kind.KAdvP
    all a: kids[root] & kind.KAdvP | {
        a.role in RMod+RSupplement
        some (earlier[a] & role.RObj)
    }
}
pred manner { attachment and some (kids[root] & role.RMod) }
pred commentReading { attachment and some (kids[root] & role.RSupplement) }
