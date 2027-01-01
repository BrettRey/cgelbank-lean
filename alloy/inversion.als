module inversion
// One selected auxiliary, one sister domain. Branches are the clauses
// sharing it. Each Gap atom carries that index, even off the Head path.
sig Branch {}
sig Gap { branch: one Branch }
one sig Input {
  onSpine: set Gap,
  loneCore: set Gap,
  auxWitness: set Gap,
  hollowWitness: set Gap
}
fact nonempty { some Branch }
pred oldSearch { one Branch and some Gap }
pred localLinks {
  all b: Branch | one b.~branch
  Gap = Input.onSpine
}
pred certificate {
  localLinks
  Gap = Input.auxWitness
  no Input.hollowWitness
}
pred stranding { some Input.onSpine & Input.loneCore }
remote: run { oldSearch and no Input.onSpine and not localLinks } for 4 expect 1
ordinary: run { certificate and one Branch and not stranding } for 4 expect 1
invertedEllipsis: run { certificate and one Branch and stranding } for 4 expect 1
shared: run { certificate and #Branch = 2 } for 4 expect 1
mixed: run { certificate and #Branch = 2 and one Input.loneCore } for 4 expect 1
weakCoordination: run { some Input.onSpine and some b: Branch | no b.~branch } for 4 expect 1
remoteBlocked: check { certificate implies no Gap - Input.onSpine } for 4 expect 0
allCovered: check { certificate implies Input.auxWitness.branch = Branch } for 4 expect 0
extraBlocked: check { certificate implies #Gap = #Branch } for 4 expect 0
wrongReading: check { certificate implies no Input.hollowWitness } for 4 expect 0
