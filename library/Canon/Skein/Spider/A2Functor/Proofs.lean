/-
Proof of Kuperberg's theorem on the A2 spider.
-/
import Canon.QuantumGroup.GenericParameterFact
import Canon.Skein.Spider.A2Invariant
import Canon.Lemmas.Skein.Spider.A2.Equivalence
import Canon.Skein.Spider.A2Functor.Statements
import Mathlib.Analysis.Complex.Basic

/-!
# The A2 spider theorem

The interpretation is the quantum state sum of webs; the non-elliptic webs correspond to the
dominant paths, which bound the invariants.
-/

open CategoryTheory MonoidalCategory

namespace Skein.A2

open QuantumGroup

/-- Over any field `K` at a non-root-of-unity unit `q : Kˣ`, the A2 spider has an interpretation
in representations of `U_q(sl_3)` that is an equivalence onto the tensor products of `V` and `V*`;
for every sign word `s` the non-elliptic webs from the empty word to `s` form a basis of their web
space, and their invariant tensors a basis of the invariants of `V_s`, and so the two spaces have
equal dimension, as Theorem 6.1 asserts for clasps of single strands.

Route: the source gets the interpretation from a count of dimensions; here it is the quantum state
sum (`Skein.A2Layers.interpretation`).  As in the source, the relations show that the non-elliptic
webs span (`Skein.A2Layers.span_basisWeb`), and their number is compared with the dimension of the
invariants.  Departures: in place of Theorem 6.2 and Lemma 6.8 on minimal cut paths, a web is grown
from each dominant path that returns to zero and every non-elliptic web is one of these
(`Skein.A2Layers.pathOf_bijective`); independence is read off from the triangular leading states
of the state sums (`Skein.A2Layers.linearIndependent_webState`).  Theorem 5.1, that the webs give
all invariants, which the source takes from Tannaka-Krein duality, is
`Skein.A2Layers.span_map_basisWeb`, from the coordinates of an invariant at these paths and without
a first fundamental theorem. -/
theorem exists_spiderFunctor_equivalence_proved {K : Type} [Field K] (q : Kˣ)
    [Fact (∀ m : ℕ, m ≠ 0 → q ^ m ≠ 1)] :
    ∃ Φ : SpiderFunctor q,
      (Φ.functor.Full ∧ Φ.functor.Faithful ∧
        Φ.functor.essImage = isTensorWord (strandRep q)) ∧
      ∀ s : List signature.Colour,
        (LinearIndependent K (basisWeb q (s := s)) ∧
          Submodule.span K (Set.range (basisWeb q (s := s))) = ⊤) ∧
        LinearIndependent K
            (fun c : {c : signature.WebClass [] s // IsNonElliptic c} =>
              Φ.invariant (basisWeb q c)) ∧
          Submodule.span K
              (Set.range fun c : {c : signature.WebClass [] s // IsNonElliptic c} =>
                Φ.invariant (basisWeb q c)) = ⊤ ∧
          Module.finrank K (𝟙_ (Spider q) ⟶ ⟨s⟩) =
            Module.finrank K
              (𝟙_ (Hopf.FDRep K (Uq K q (RootDatum.rootLattice (glCartan 3)))) ⟶
                tensorWord (strandRep q) s) := by
  exact ⟨A2Layers.interpretation q,
    ⟨(A2Layers.full_and_faithful_interpretation q).1,
      (A2Layers.full_and_faithful_interpretation q).2, A2Layers.essImage_interpretation q⟩,
    fun s => ⟨⟨A2Layers.linearIndependent_basisWeb q s, A2Layers.span_basisWeb q s⟩,
      A2Layers.linearIndependent_invariant q s, A2Layers.span_invariant q s,
      (LinearEquiv.ofBijective _ (A2Layers.bijective_mapLin q s)).finrank_eq.trans
        (A2Layers.invariantEquiv q s).finrank_eq⟩⟩

/-- Specialization of Kuperberg's A2 spider equivalence to `ℂ(q)`. -/
theorem exists_spiderFunctor_equivalence_ratFunc_complex :
    ∃ Φ : SpiderFunctor (Units.mk0 (RatFunc.X : RatFunc ℂ) RatFunc.X_ne_zero),
      (Φ.functor.Full ∧ Φ.functor.Faithful ∧
        Φ.functor.essImage =
          isTensorWord (strandRep (Units.mk0 (RatFunc.X : RatFunc ℂ) RatFunc.X_ne_zero))) ∧
      ∀ s : List signature.Colour,
        (LinearIndependent (RatFunc ℂ)
            (basisWeb (Units.mk0 (RatFunc.X : RatFunc ℂ) RatFunc.X_ne_zero) (s := s)) ∧
          Submodule.span (RatFunc ℂ)
            (Set.range (basisWeb (Units.mk0 (RatFunc.X : RatFunc ℂ) RatFunc.X_ne_zero)
              (s := s))) = ⊤) ∧
        LinearIndependent (RatFunc ℂ)
            (fun c : {c : signature.WebClass [] s // IsNonElliptic c} =>
              Φ.invariant (basisWeb (Units.mk0 (RatFunc.X : RatFunc ℂ) RatFunc.X_ne_zero) c)) ∧
          Submodule.span (RatFunc ℂ)
              (Set.range fun c : {c : signature.WebClass [] s // IsNonElliptic c} =>
                Φ.invariant
                  (basisWeb (Units.mk0 (RatFunc.X : RatFunc ℂ) RatFunc.X_ne_zero) c)) = ⊤ ∧
          Module.finrank (RatFunc ℂ)
              (𝟙_ (Spider (Units.mk0 (RatFunc.X : RatFunc ℂ) RatFunc.X_ne_zero)) ⟶ ⟨s⟩) =
            Module.finrank (RatFunc ℂ)
              (𝟙_ (Hopf.FDRep (RatFunc ℂ)
                  (Uq (RatFunc ℂ) (Units.mk0 (RatFunc.X : RatFunc ℂ) RatFunc.X_ne_zero)
                    (RootDatum.rootLattice (glCartan 3)))) ⟶
                tensorWord
                  (strandRep (Units.mk0 (RatFunc.X : RatFunc ℂ) RatFunc.X_ne_zero)) s) :=
  exists_spiderFunctor_equivalence_proved (Units.mk0 (RatFunc.X : RatFunc ℂ) RatFunc.X_ne_zero)

end Skein.A2
