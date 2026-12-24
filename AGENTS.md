# AGENTS.md — Quantum Topology in Lean (Harness Index)

This repository is a harnessed fork/mirror of the Lean 4 *Quantum Topology* library (421 pinnacles, 1,819+ proved results, 356,343 Lean files, Lean 4.33.1 / Mathlib v4.33.1) with static GitHub Pages publishing and downstream reuse tooling for `litlfred/qou`.

See [`HARNESS.md`](HARNESS.md) for the full technical specification, CSV schemas, and `[CommRing R]` porting guide.

## 1. Non-Invasive Upstream Policy

- **Do not modify upstream Lean or generated site content** (`library/`, `wiki/`, `browse/`, `english/`, `pinnacles/`, `audit/`, `third_party/`) unless explicitly tasked with an upstream mathematical or audit edit.
- Harness documentation, scripts, and CI live strictly in `AGENTS.md`, `HARNESS.md`, `scripts/`, and `.github/workflows/`.
- Always respect `LICENSE` (Apache 2.0 for code), `LICENSE-CC-BY-4.0` (CC BY 4.0 for text), `NOTICE`, and `ATTRIBUTION.md`.

## 2. Mandatory Zero-Fault & Axiom Gate (Before Reusing Any Result)

Never cite, import, or port a declaration from `library/` without first running the zero-fault gate:

```bash
python3 -I scripts/query_pinnacles.py --pinnacle <slug>
python3 -I scripts/query_pinnacles.py --search "<topic>" --clean-only --base-ring
```

A declaration is **eligible for downstream reuse** only if:
1. **`pinnacles/axioms.csv`** lists only `{propext, Classical.choice, Quot.sound}` (no custom axioms, no `sorryAx`, no `native_decide`).
2. **`audit/known-faults.csv`** has no critical/major/unrepaired fault on the declaration or its pinnacle.
3. **`pinnacles/definitions-under-review.csv`** and **`pinnacles/openly-stated-differences.csv`** do not flag a missing equivalence or source mismatch for the declaration.
4. **`pinnacles/claims-lean-contradicts.csv`** does not list the statement as a formal contradiction (unless you specifically want the counterexample).
5. **`audit/9d-left-out-parts.csv`** does not omit the clause you need.
6. The corresponding `library/Check/R*.lean` file typechecks the proof against the `Statements.lean` signature.

## 3. `[CommRing R]` Generalization Rule (for `litlfred/qou`)

`litlfred/qou` is **ring-first** (arbitrary `[CommRing R]`, cleared denominators, divided powers, zero fractions/transcendentals in algebraic cores). Much of `library/Canon/` works over `ℂ`, `ℝ`, `ℚ`, or `[Field K]`.

When adapting any result for `qou`:
1. Inspect the base ring with `scripts/query_pinnacles.py --base-ring`.
2. Replace `[Field K]` / `ℂ` / `ℝ` / `ℚ` with `[CommRing R]` (plus explicit units `q * qi = 1` or invertibility hypotheses like `[Invertible (2 : R)]` only where algebraically unavoidable).
3. Clear all fractions into ring-level polynomial identities before proving.
4. Re-verify axioms (`#print axioms`) and respect `qou`'s strangler ratchets.

## 4. Publishing & Quality Gates

- **Scrub gate (mandatory before every commit):**
  ```bash
  python3 -I tools/scrub_check.py scripts
  ```
  (Never commit machine paths, emails, UUIDs, credentials, archives, or `_site/`.)
- **Local Pages preview build:**
  ```bash
  python3 -I scripts/build-pages.py --out _site
  ```
- **GitHub Pages deployment:** `.github/workflows/pages.yml` automatically stages `_site/` via sparse checkout (excluding the 4.7 GB `library/` tree and rewriting `browse/` links to GitHub's `blob/main/library/` viewer) and deploys to `https://litlfred.github.io/quantum-topology/`.
