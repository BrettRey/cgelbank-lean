import Manual.Graph
import Manual.Misc

/-! Appendix B.1 and §6.3.4. Check what can be recovered without
an external copy of the untokenized source. Spacing and capitalization
are checked separately against independent evidence in Source. -/
namespace Bank.Surface
open Graph Construction

def compact (s : String) := String.ofList (s.toList.filter (!·.isWhitespace))
def folded (s : String) := (compact s).toLower
def piece : Segment → String
  | .token s | .punct s => s

def segmentation (w : Token) :=
  w.subtokens.isEmpty || (w.text.any fun original =>
    w.subtokens.length ≥ 2 && w.subtokens.all (fun s => !(compact (piece s)).isEmpty) &&
    compact (String.join (w.subtokens.map piece)) == compact original)

theorem reassemble {w : Token} (ok : segmentation w) (split : w.subtokens ≠ []) :
    ∃ original, w.text = some original ∧ w.subtokens.length ≥ 2 ∧
      compact (String.join (w.subtokens.map piece)) = compact original := by
  cases e : w.text with
  | none => simp [segmentation,split,e] at ok
  | some s =>
    simp [segmentation,split,e] at ok
    exact ⟨s,rfl,ok.1.1,ok.2⟩

def tokenOK (w : Token) :=
  w.text.all (fun s => !(compact s).isEmpty) && segmentation w &&
  (w.subtokens.isEmpty || w.subtokens.any fun
    | .token _ => true
    | .punct _ => false)

def malformed (t : Tree) := (positions t).filterMap fun x => match x.tree with
  | .word _ w _ => if tokenOK w then none else some x.path
  | _ => none

-- Only a currency N heading Nom in a quantity NP may appear
-- before its amount in the source. Include common prefixed forms.
def currencySign (s : String) := s.toList.getLast?.any fun c =>
  ['$', '¢', '£', '¤', '¥', '֏', '؋', '৳', '฿', '៛', '￥', '＄'].contains c ||
    (0x20A0 ≤ c.toNat && c.toNat ≤ 0x20CF)

-- All spelling alternatives preserve the number of pieces. Move
-- the sign with any leading punctuation. Trailing punctuation stays after the amount.
def currencyForms (a : Misc.Amount) (xs : List String) : List (List String) := Id.run do
  let some s := a.sign.text | return []
  if !currencySign s then return []
  let pivot := (Misc.original a.preceding).length
  let pos := pivot + a.sign.before.length
  if xs[pos]? != some s then return []
  let start := (Misc.original a.leading).length
  let ds := xs.drop start |>.take (Misc.original a.quantity).length
  let rest := (xs.take pivot).drop (start + ds.length) ++ xs.drop (pos+1)
  return (List.range ds.length).map fun i =>
    xs.take start ++ ds.take i ++ a.sign.before ++ [s] ++ ds.drop i ++ rest

mutual
def spellings : Tree → List (List String)
  | .word _ w _ => [Misc.original [w]]
  | .gap _ => [[]]
  | .triangle .. => []
  | .node c es i =>
    let raw := combinations es
    if c != ph .NP then raw else
      match Misc.amountParts (.node c es i) with
      | some a => raw ++ raw.flatMap (currencyForms a)
      | none => raw

def combinations : List (Role × Tree) → List (List String)
  | [] => [[]]
  | (_,t)::es =>
    let rest := combinations es
    (spellings t).flatMap (fun xs => rest.map (xs ++ ·))
end

def agrees (text : String) (t : Tree) :=
  (spellings t).any (fun xs => folded (String.join xs) == folded text)

theorem spelled {text t} (ok : agrees text t) :
    ∃ xs ∈ spellings t, folded (String.join xs) = folded text := by
  simpa [agrees] using ok

#print axioms reassemble
#print axioms spelled
end Bank.Surface
