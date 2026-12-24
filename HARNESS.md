# HARNESS.md — Harness Specification for `litlfred/quantum-topology`

This document specifies the operational harness around the Lean 4 *Quantum Topology* library: repository structure, audit/fault gates, query tooling, GitHub Pages publishing, and the `[CommRing R]` generalization workflow for downstream formalization in `litlfred/qou`.

## 1. Repository Inventory

| Path | Role | Approx. Size | Files | Included in Pages? |
|---|---|---:|---:|---|
| `wiki/` | 421 pinnacles wiki, books of background, and papers (`wiki/index.html`, `wiki/data/`, `wiki/papers/`) | ~401 MB | 1,269 | Yes |
| `browse/` | Offline formal browser for every result, definition, source, and Lean contradiction | ~213 MB | 15,246 | Yes (`.lean` links rewritten to GitHub) |
| `pinnacles/` | Master CSV indices (`pinnacles.csv`, `results.csv`, `axioms.csv`, `definitions.csv`, etc.) | ~11 MB | 10 | Yes |
| `audit/` | AI and mathematician audit tables (`known-faults.csv`, `9d-left-out-parts.csv`, etc.) | ~10 MB | 18 | Yes |
| `third_party/` | Local MathJax bundle (`third_party/mathjax/mathjax.js`) and Mathlib license | ~2.1 MB | 3 | Yes |
| `docs/` | Library reading conventions (`docs/conventions.md`) | ~16 KB | 1 | Yes |
| `english/` | AI back-translations of definitions and statements | ~55 MB | — | Excluded (already surfaced via `wiki/` and `browse/`) |
| `library/` | Lean 4.33.1 / Mathlib v4.33.1 source (`Canon/` and `Check/`) | ~4.7 GB | 356,343 | Excluded (>1 GB limit); linked via GitHub `blob/main/library/` |

**Published site budget:** ~638 MB across ~16,560 files, comfortably within GitHub Pages' 1 GB published-site limit.

## 2. Lean Architecture & Verification Model

Inside `library/` (`leanprover/lean4:v4.33.1`, Mathlib `v4.33.1`):
- **Statement (`*Statements.lean`):** declares `foo` ending in `sorry` intentionally so proof files cannot alter the target signature.
- **Proof (`*Proofs*.lean`):** proves `foo_proved` without `sorry`.
- **Check (`Check/R*.lean`):** unifies `foo_proved` against the type of `foo` and prints its axiom footprint.

To verify a single result locally (never build all 356,343 files in one pass unless on a large build server):

```bash
cd library
lake exe cache get
lake build Check.R0001
```

## 3. Audit & Zero-Fault Gate

Before reusing any theorem or definition from this repository, check every table below (automated by `scripts/query_pinnacles.py`):

| File | Gate Condition |
|---|---|
| `pinnacles/axioms.csv` | Axiom set must be a subset of `{propext, Classical.choice, Quot.sound}` |
| `audit/known-faults.csv` | No critical or major fault on the target declaration or its pinnacle |
| `pinnacles/definitions-under-review.csv` | Target pinnacle has no definition awaiting equivalence proof |
| `pinnacles/openly-stated-differences.csv` | Any intentional divergence from the cited source is understood and acceptable |
| `pinnacles/claims-lean-contradicts.csv` | Target claim is not formally refuted under the library's reading |
| `audit/9d-left-out-parts.csv` | Required clauses of the source theorem are not omitted |

## 4. Harness CLI Tools

### 4.1 Querying Pinnacles, Faults, and Base Rings (`scripts/query_pinnacles.py`)

Zero-dependency Python 3 tool (run with `python3 -I` for isolation):

```bash
# Repository-wide summary
python3 -I scripts/query_pinnacles.py --summary

# Search pinnacles & results by regex (topic, Lean identifier, or statement text)
python3 -I scripts/query_pinnacles.py --search "hecke|braid|quantum group|jones|turaev"

# Apply the mandatory zero-fault gate and inspect Lean base rings
python3 -I scripts/query_pinnacles.py --search "temperley|hecke|ribbon|modular" --clean-only --base-ring

# Full dossier for a single pinnacle (results, axioms, faults, differences, contradictions)
python3 -I scripts/query_pinnacles.py --pinnacle dehornoy-ordering

# Emit structured JSON for automated pipelines
python3 -I scripts/query_pinnacles.py --search "yang-baxter" --clean-only --json
```

### 4.2 Staging the GitHub Pages Site (`scripts/build-pages.py`)

Stages a self-contained static site into `_site/` without modifying any tracked upstream files:

```bash
python3 -I scripts/build-pages.py --out _site
```

What `build-pages.py` does:
1. Emits `.nojekyll` at the site root so GitHub Pages serves all assets verbatim.
2. Stages `wiki/`, `third_party/`, `pinnacles/`, `audit/`, `docs/`, and root documentation files.
3. Stages `browse/` while rewriting relative `../library/...` and `../../library/...` hyperlinks in HTML files to `https://github.com/litlfred/quantum-topology/blob/main/library/...` so every Lean source link works online even though the 4.7 GB `library/` tree is excluded from Pages.
4. Generates a root portal `index.html` (with live counts read from `pinnacles/*.csv` and `audit/*.csv`) and a `data.html` directory index for all CSV and Markdown tables.
5. Enforces a hard 950 MB size ceiling so deployments cannot silently breach GitHub Pages' 1 GB limit.

### 4.3 Publishing Scrub Check (`tools/scrub_check.py`)

Run before committing any harness change:

```bash
python3 -I tools/scrub_check.py scripts
```

## 5. GitHub Pages Publishing Workflow

`.github/workflows/pages.yml` publishes `https://litlfred.github.io/quantum-topology/` via official GitHub Actions Pages (`actions/configure-pages`, `actions/upload-pages-artifact`, `actions/deploy-pages`):
- Uses `actions/checkout@v4` with **cone-mode `sparse-checkout`** covering only `wiki`, `browse`, `third_party`, `pinnacles`, `audit`, `docs`, `scripts`, and root files — avoiding a 4.7 GB / 356,343-file checkout of `library/` on the runner.
- Builds `_site/` via `python3 -I scripts/build-pages.py --out _site`.
- Uploads and deploys `_site/` on pushes to `main` (when site or harness paths change) and on manual `workflow_dispatch`.

## 6. `[CommRing R]` Generalization Workflow (for `litlfred/qou`)

When harvesting a verified result from `library/Canon/` into `litlfred/qou`:
1. **Pass the Zero-Fault Gate** (`scripts/query_pinnacles.py --pinnacle <slug> --clean-only --base-ring`).
2. **Audit scalar assumptions:** inspect imports and typeclass binders in the `Statements.lean` and `Proofs*.lean` files for `Field`, `DivisionRing`, `ℂ`, `ℝ`, `ℚ`, `Complex`, `Real`, `Rat`, `Invertible`, or `CharZero`.
3. **Lift to `[CommRing R]`:**
   - Replace field divisions `a / b` with cleared polynomial equations or explicit unit witnesses `q * qi = 1`.
   - Replace characteristic-zero denominators (`n!`, `[n]_q!`) with divided-power identities or explicit `[Invertible ...]` hypotheses.
   - Keep `autoImplicit := false` and verify `#print axioms` stays within `{propext, Classical.choice, Quot.sound}`.
4. **Record provenance:** cite the exact pinnacle slug, `Check/R*.lean` number, and original literature attribution from `pinnacles/results.csv` (respecting Apache 2.0 / `NOTICE` / `ATTRIBUTION.md`).
