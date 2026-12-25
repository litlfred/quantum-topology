/-
The non-elliptic A2 webs are a basis of the web spaces.
-/
import Canon.Lemmas.Skein.Spider.A2.WebBasis

/-!
# The basis webs of the A2 spider

Kuperberg defines the web space of a sign word as the space of formal combinations of the
non-elliptic webs, in which the three relations evaluate the other webs.  Over any commutative ring
and for any unit parameter (roots of unity included), the non-elliptic webs form a basis of the
space of morphisms of the presented spider.
-/

namespace Skein.A2

open CategoryTheory MonoidalCategory PlanarWebSignature

/-- **The non-elliptic webs are a basis** of the webs with ends `s` modulo the three relations of
the A2 spider, over any commutative ring and for any unit parameter `q : Kˣ`. -/
theorem exists_basis_modulo_relations {K : Type*} [CommRing K] (q : Kˣ)
    (s : List signature.Colour) :
    ∃ b : Module.Basis {c : signature.WebClass [] s // IsNonElliptic c} K
        ((⟨[]⟩ : PlanarWebCategory signature (relations q)) ⟶ ⟨s⟩),
      ∀ c, b c = PlanarWebCategory.ofWebClass c.1 :=
  ⟨.mk (A2Layers.linearIndependent_basisWeb q s) (A2Layers.span_basisWeb q s).ge,
    fun c => Module.Basis.mk_apply _ _ c⟩

end Skein.A2
