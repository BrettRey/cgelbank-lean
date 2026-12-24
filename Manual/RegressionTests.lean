import Manual.Independence
import Manual.Chapter3Tests

namespace Bank.Regression
open Tests ChapterThree Graph

-- §§6.2.1, 6.2.4. When both fields occur, :t takes precedence
-- even if the correction has already appeared.
def parsedAs (s : String) (w : Token) :=
  match Bank.Format.read s with
  | .ok [r] => Bank.Format.same r.tree (.word .Npro w {})
  | _ => false

#guard parsedAs "(N_pro :p \"(\" :correct \"it\" :p \")\" :p \".\")"
  {text := none, correct := some "it", before := ["("], after := [")","."]}
#guard parsedAs "(N_pro :correct \"it\" :p \"(\" :t \"ti\" :p \")\")"
  {text := some "ti", correct := some "it", before := ["("], after := [")"]}

-- §6.3.4. Test both source order and the supplied quantity reading.
def cash := branch .PP [head (leaf .P "in"),edge .Obj (np "cash")]
def unitNom := branch .Nom [head (leaf .N "$")]
def amount (n : Tree) := branch .NP [edge .Det (ChapterTwo.dp "300"),head n]
def modified := amount (branch .Nom [head (leaf .N "$"),edge .Mod cash])
def layered := amount (branch .Nom [head unitNom,edge .Mod cash])
def peripheral := branch .NP [edge .Supplement (np "say"),edge .Det (ChapterTwo.dp "300"),
  head unitNom,edge .Supplement (np "approximately")]
#guard [modified,layered].all fun t => Surface.agrees "$300 in cash" t &&
  Surface.agrees "300 $ in cash" t && !Surface.agrees "$300" t &&
  Orthography.currency t ["300"] "$"
#guard Surface.agrees "say $300 approximately" peripheral
#guard Surface.agrees "($300)" (amount (branch .Nom [head
  (.word .N {text := some "$",before := ["("],after := [")"]} {})]))
#guard !Surface.agrees "$say 300 approximately" peripheral
#guard !Surface.agrees "$300 cash" (amount (branch .Nom [head (leaf .N "cash"),edge .Mod unitNom]))
#guard (Document.checked ⟨["# sent_id = a","# sent_num = 1","# text = $300 in cash",
  "# sent = 300 $ in cash"],modified⟩).toOption.isSome

-- §§2.2.1, 5.4.2. Nonprojecting words still have function restrictions.
def badArgument (c : Lex) (s : String) := branch .Clause [edge .Subj (leaf c s),
  head (branch .VP [head (.word .V {text := some "sleep",xpos := some "VBP"} {})])]
#guard [badArgument .Coordinator "and",badArgument .Sdr "that"].all fun t =>
  !Manual.recordOK ⟨[],t⟩ (Independence.submission t) && !(Projection.issues t).isEmpty
#guard !projected .Sdr (.simple .Obj) (ph .VP)
#guard projected .Sdr (.simple .Marker) (ph .Clause)
#guard projected .Sdr (.simple .Coordinate) (.one .coordination)
#guard (Manual.pending (branch .PP [head (leaf .P "in"),edge .Obj (gap "x")]) []).contains .possibleStranding

-- §§3.2.4, 6.1.1. Only Head VPs can intervene above the local host.
def marked := branch .VP [head (branch .VP [edge .MarkerHead (leaf .Sdr "to")])]
def negated (f : Fn) := branch .Clause [head (branch .VP [
  edge .Mod (branch .AdvP [head (leaf .Adv "not")]),edge f marked])]
#guard Sharing.infer (negated .Head) == some [⟨[0,1],.simple .Marker,[0,1,0,0]⟩]
#guard noViolation (negated .Head)
#guard (Sharing.infer (negated .Comp)).isNone

-- §4.1. Include the intervening inversion level. The overt focus
-- supplies the index of both the PredComp and the stranded object.
def question (front obj : String) :=
  let n := cl "it" (branch .VP [head (gap "y"),edge .PredComp (gap "x")])
  let pp := branch .PPstrand [head (leaf .P "in"),edge .Obj (gap obj)]
  let r := branch .ClauseRel [sub "she",head (base .V "put" [edge .Obj (np "it"),edge .Comp pp])]
  pre (indexed front .NP "Which") (pre (frontAux "was" "y") (post n r))
def reads (t : Tree) (k : Manual.Reading) :=
  (Dependency.site t [1,1]).any fun x => Manual.holds x k
#guard reads (question "x" "x") (.cleft true)
#guard reads (question "x" "x") (.cleftAt [0,1,1] [1] (.relative [1,1,2,1] .Obj))
#guard !reads (question "z" "x") (.cleft true)
#guard !reads (question "x" "z") (.cleft true)
#guard !reads (question "x" "x") (.cleftAt [0,1,1] [1] (.relative [1,1,2,1] .Subj))

-- A domain with matching endpoints still needs a construction witness.
def fronted := pre (indexed "x" .NP "what") (cl "she" (base .V "saw" [edge .Obj (gap "x")]))
def link : Dependency.Witness := ⟨[0],[1],.Obj,.otherAntecedent⟩
#guard Dependency.verifies fronted [1,1,1] link
#guard !Dependency.supported fronted [1,1,1] link
#guard Dependency.supported fronted [1,1,1] {link with source := .preposed}

end Bank.Regression
