/-
Kuperberg's theorem on the A2 spider.
-/
import Canon.Skein.Spider.A2Invariant
import Mathlib.LinearAlgebra.Dimension.Finrank

/-!
# The A2 spider presents the invariant theory of `U_q(sl_3)`

The statement of Kuperberg's theorem: over any field `K` at a unit parameter `q : Kˣ` that is not
a root of unity (in particular over `ℂ(q)`), the A2 spider is equivalent to the category of tensor
products of `V` and `V*`, and the non-elliptic webs form bases of its web spaces.
-/

open CategoryTheory MonoidalCategory

namespace Skein.A2

open QuantumGroup

/-- Over any field `K` at a unit parameter `q : Kˣ` that is not a root of unity, the A2 spider has
an interpretation in representations of `U_q(sl_3)` that is an equivalence onto the tensor products
of `V` and `V*`; for every sign word `s` the non-elliptic webs from the empty word to `s` form a
basis of their web space, and their invariant tensors a basis of the invariants of `V_s`, and so
the two spaces have equal dimension, as Theorem 6.1 asserts for clasps of single strands.

First proved or stated (we believe): Kuperberg (1996), Spiders for rank 2 Lie algebras; Kuperberg (1994), The quantum G2 link invariant [spanning and consistency, latter independently Jaeger].
See more: kuperberg-spiders p.20
Convention: over any field `K` with a non-root-of-unity unit `q : Kˣ`, where the source specializes to `ℂ(q)` (the web-space basis itself holds over any commutative ring and any unit `q : Kˣ` by `Skein.A2.exists_basis_basisWeb`).
Catalogue: qt-thm-w-kuperberg-s-a2-spider-theorem -/
theorem exists_spiderFunctor_equivalence {K : Type} [Field K] (q : Kˣ)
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
                tensorWord (strandRep q) s) := sorry

end Skein.A2
