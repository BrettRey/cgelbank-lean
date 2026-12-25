/- The path abstraction of alloy/spine.als, with no bound on path length.
   Node names and fused sites can have different types. parent is the
   inverse of down, restricted to nominal head edges. top means NP.
   A slot is a higher Nom with room for exactly one additional Mod.
   The caller supplies the path and vacancy analysis of the primary tree. -/
namespace Bank.FusionPaths
variable {N F : Type}

structure Paths (N F : Type) where
  parent : N → Option N
  top : N → Prop
  stop : ∀ n, top n → parent n = none
  start : F → N
  tip : N → Option F
  slot : N → Prop

inductive Up (p : Paths N F) : N → N → Prop
  | here (n) : Up p n n
  | step {n m t} : p.parent n = some m → Up p m t → Up p n t

theorem top_unique {p : Paths N F} {n x y : N} (hx : p.top x) (hy : p.top y)
    (a : Up p n x) (b : Up p n y) : x = y := by
  induction a with
  | here =>
    cases b with
    | here => rfl
    | step h _ => rw [p.stop _ hx] at h; contradiction
  | step h _ ih =>
    cases b with
    | here => rw [p.stop _ hy] at h; contradiction
    | step k tail =>
      cases Option.some.inj (h.symm.trans k)
      exact ih hx tail

structure Allowed (p : Paths N F) (a : F → N) : Prop where
  same : ∀ f, p.tip (a f) = some f
  path : ∀ f, Up p (p.start f) (a f)
  host : ∀ f, p.slot (a f) ∨ p.top (a f)

def Filled (p : Paths N F) (a : F → N) := ∀ n, p.slot n → ∃ f, a f = n

-- A mandatory slot forces its own tip. No binary count is needed here
-- once the eligible Nom hosts and the mandatory slots coincide.
theorem forced {p : Paths N F} {a b : F → N} (ha : Allowed p a)
    (hb : Allowed p b) (full : Filled p b) (f : F) (s : p.slot (a f)) :
    a f = b f := by
  obtain ⟨g,h⟩ := full _ s
  have t := hb.same g
  rw [h,ha.same] at t
  cases Option.some.inj t
  exact h.symm

theorem recover {p : Paths N F} {a b : F → N} (ha : Allowed p a)
    (hb : Allowed p b) (fa : Filled p a) (fb : Filled p b) : a = b := by
  funext f
  rcases ha.host f with s|x
  · exact forced ha hb fb f s
  rcases hb.host f with s|y
  · exact (forced hb ha fa f s).symm
  exact top_unique x y (ha.path f) (hb.path f)

/-- At a higher Nom the primary Head already contributes one daughter.
    Count other integrated primary daughters separately. Supplements do
    not enter the count. A host can take at most one secondary edge
    because the descending path determines its tip. -/
structure Layout (N F : Type) extends Paths N F where
  higher : N → Prop
  separate : ∀ n, higher n → ¬ top n
  others : N → Nat
  vacancy : ∀ n, slot n ↔ higher n ∧ others n = 0

noncomputable def count (d : Layout N F) (a : F → N) (n : N) : Nat := by
  classical
  exact 1 + d.others n + if ∃ f, a f = n then 1 else 0

structure Expanded (d : Layout N F) (a : F → N) : Prop where
  same : ∀ f, d.tip (a f) = some f
  path : ∀ f, Up d.toPaths (d.start f) (a f)
  host : ∀ f, d.higher (a f) ∨ d.top (a f)
  binary : ∀ n, d.higher n → count d a n = 2

theorem reduce {d : Layout N F} {a : F → N} (h : Expanded d a) :
    Allowed d.toPaths a ∧ Filled d.toPaths a := by
  constructor
  · refine ⟨h.same, h.path, fun f => ?_⟩
    rcases h.host f with m|t
    · have n := h.binary _ m
      have present : ∃ g, a g = a f := ⟨f,rfl⟩
      rw [count, if_pos present] at n
      exact .inl ((d.vacancy _).mpr ⟨m,by omega⟩)
    · exact .inr t
  · intro n hn
    obtain ⟨m,z⟩ := (d.vacancy _).mp hn
    have k := h.binary _ m
    apply Classical.byContradiction
    intro empty
    rw [count, if_neg empty, z] at k
    contradiction

-- The role bit is true for Det and false for Mod.
def Labels (d : Layout N F) (a : F → N) (r : F → Bool) :=
  ∀ f, if r f then d.top (a f) else d.higher (a f)

theorem expanded_unique {d : Layout N F} {a b : F → N} {r s : F → Bool}
    (ha : Expanded d a) (hb : Expanded d b) (hr : Labels d a r) (hs : Labels d b s) :
    a = b ∧ r = s := by
  obtain ⟨xa,fa⟩ := reduce ha
  obtain ⟨xb,fb⟩ := reduce hb
  have e := recover xa xb fa fb
  subst b
  refine ⟨rfl, ?_⟩
  funext f
  specialize hr f
  specialize hs f
  cases er : r f <;> cases es : s f <;> simp [er,es] at hr hs ⊢
  · exact d.separate _ hr hs
  · exact d.separate _ hs hr

#print axioms expanded_unique

-- Lower Nom (0), higher Nom (1), NP (2). If a unary Nom may
-- remain unfilled, the same tip can supply either Mod or Det.
def chain : Paths Nat Unit where
  parent n := if n < 2 then some (n+1) else none
  top n := n = 2
  stop := by intro n h; subst n; rfl
  start _ := 0
  tip n := if n ≤ 2 then some () else none
  slot n := n = 1

theorem optional_collision :
    ∃ a b, Allowed chain a ∧ Allowed chain b ∧ Filled chain a ∧
      ¬ Filled chain b ∧ a ≠ b := by
  refine ⟨fun _ => 1, fun _ => 2, ?_, ?_, ?_, ?_, ?_⟩
  · exact ⟨fun _ => rfl, fun _ => .step (m := 1) rfl (.here _), fun _ => .inl rfl⟩
  · exact ⟨fun _ => rfl, fun _ => .step (m := 1) rfl (.step (m := 2) rfl (.here _)), fun _ => .inr rfl⟩
  · exact fun _ h => ⟨(),h.symm⟩
  · intro h
    obtain ⟨_, e⟩ := h 1 rfl
    exact (by decide : (2 : Nat) ≠ 1) e
  · intro h
    have e : (1 : Nat) = 2 := congrFun h ()
    contradiction

#print axioms recover
#print axioms optional_collision
end Bank.FusionPaths
