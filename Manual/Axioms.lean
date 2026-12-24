import Lean
import Manual.Source
import Manual.Unique
import Manual.Independence

import Manual.Tests
import Manual.LexicalTests
import Manual.Chapter3Tests
import Manual.PackagingTests
import Manual.SharingTests
import Manual.Chapter4Tests
import Manual.DependencyTests
import Manual.Chapter5Tests
import Manual.BranchingTests
import Manual.CoordContextTests
import Manual.Chapter6Tests
import Manual.EllipsisTests
import Manual.OrthographyTests
import Manual.SourceTests
import Manual.CrossTests
import Manual.RegressionTests

-- Share the visited set across declarations to traverse each dependency once.
open Lean in
run_cmd do
  let env ← getEnv
  let mut state : CollectAxioms.State := {}
  let mut total := 0
  for (name, info) in env.constants do
    let some idx := env.getModuleIdxFor? name | continue
    unless `Manual |>.isPrefixOf env.header.moduleNames[idx.toNat]! do continue
    unless (info matches .thmInfo _ | .axiomInfo _) do continue
    let (_, next) := ((CollectAxioms.collect name).run env).run state
    for ax in next.axioms.extract state.axioms.size next.axioms.size do
      unless #[``propext, ``Classical.choice, ``Quot.sound].contains ax do
        throwError "{name} depends on unexpected axiom {ax}"
    state := next
    total := total + 1
  if total == 0 then throwError "No theorems checked"
  logInfo m!"Checked dependencies of {total} theorem and axiom declarations"
