#!/usr/bin/env python3
"""Harness CLI for querying pinnacles, audit faults, axioms, and base rings.

Zero external dependencies (Python 3 stdlib only). Safe to run with `python3 -I`.

Examples:
    python3 -I scripts/query_pinnacles.py --summary
    python3 -I scripts/query_pinnacles.py --search "hecke|braid|jones" --clean-only --base-ring
    python3 -I scripts/query_pinnacles.py --pinnacle dehornoy-ordering
    python3 -I scripts/query_pinnacles.py --search "modular" --clean-only --json
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

STANDARD_AXIOMS = {"propext", "Classical.choice", "Quot.sound"}

BASE_RING_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("CommRing", re.compile(r"\bCommRing\b")),
    ("Ring", re.compile(r"\b(?:Semi)?Ring\b")),
    ("Field", re.compile(r"\bField\b")),
    ("Complex", re.compile(r"ℂ|\bComplex\b")),
    ("Real", re.compile(r"ℝ|\bReal\b")),
    ("Rat", re.compile(r"ℚ|\bRat\b")),
    ("Int", re.compile(r"ℤ|\bInt\b")),
    ("Nat", re.compile(r"ℕ|\bNat\b")),
    ("CharZero", re.compile(r"\bCharZero\b")),
    ("Invertible", re.compile(r"\bInvertible\b")),
]


def load_csv(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def classify_base_ring(repo_root: Path, rel_file: str) -> dict[str, object]:
    """Inspect a Lean file under library/ for scalar ring/field signatures."""
    if not rel_file:
        return {"present": False, "tags": [], "commring_ready": None}
    full = repo_root / "library" / rel_file
    if not full.exists():
        return {"present": False, "tags": [], "commring_ready": None}
    text = full.read_text(encoding="utf-8", errors="replace")
    tags = [name for name, rx in BASE_RING_PATTERNS if rx.search(text)]
    uses_field = any(t in tags for t in ("Field", "Complex", "Real", "Rat"))
    uses_ring = any(t in tags for t in ("CommRing", "Ring", "Int", "Nat"))
    commring_ready = (not uses_field) and uses_ring
    return {"present": True, "tags": tags, "commring_ready": commring_ready}


class CorpusIndex:
    def __init__(self, repo_root: Path) -> None:
        self.root = repo_root
        self.pinnacles = load_csv(repo_root / "pinnacles" / "pinnacles.csv")
        self.results = load_csv(repo_root / "pinnacles" / "results.csv")
        self.axioms_rows = load_csv(repo_root / "pinnacles" / "axioms.csv")
        self.under_review = load_csv(repo_root / "pinnacles" / "definitions-under-review.csv")
        self.open_diffs = load_csv(repo_root / "pinnacles" / "openly-stated-differences.csv")
        self.contradictions = load_csv(repo_root / "pinnacles" / "claims-lean-contradicts.csv")
        self.known_faults = load_csv(repo_root / "audit" / "known-faults.csv")
        self.left_out = load_csv(repo_root / "audit" / "9d-left-out-parts.csv")

        titles_path = repo_root / "pinnacles" / "titles.json"
        self.titles: dict[str, str] = {}
        if titles_path.exists():
            raw_titles = json.loads(titles_path.read_text(encoding="utf-8"))
            if isinstance(raw_titles, dict):
                self.titles = {str(k): str(v) for k, v in raw_titles.items()}

        self.pinnacle_by_slug = {r["pinnacle"]: r for r in self.pinnacles if r.get("pinnacle")}
        self.axioms_by_no = {r["no"]: r for r in self.axioms_rows if r.get("no")}
        self.axioms_by_name = {r["lean_name"]: r for r in self.axioms_rows if r.get("lean_name")}

        self.faults_by_pinnacle: dict[str, list[dict[str, str]]] = defaultdict(list)
        for row in self.known_faults:
            for slug in re.split(r"[;,\s]+", row.get("pinnacles", "").strip()):
                if slug:
                    self.faults_by_pinnacle[slug].append(row)

        self.review_by_pinnacle: dict[str, list[dict[str, str]]] = defaultdict(list)
        for row in self.under_review:
            if row.get("pinnacle"):
                self.review_by_pinnacle[row["pinnacle"]].append(row)

        self.diffs_by_pinnacle: dict[str, list[dict[str, str]]] = defaultdict(list)
        for row in self.open_diffs:
            if row.get("pinnacle"):
                self.diffs_by_pinnacle[row["pinnacle"]].append(row)

        self.contra_by_pinnacle: dict[str, list[dict[str, str]]] = defaultdict(list)
        for row in self.contradictions:
            if row.get("pinnacle"):
                self.contra_by_pinnacle[row["pinnacle"]].append(row)

        self.results_by_pinnacle: dict[str, list[dict[str, str]]] = defaultdict(list)
        for row in self.results:
            for slug in re.split(r"[;,\s]+", row.get("pinnacles", "").strip()):
                if slug:
                    self.results_by_pinnacle[slug].append(row)

    def pinnacle_gate(self, slug: str) -> dict[str, object]:
        p = self.pinnacle_by_slug.get(slug, {})
        faults = self.faults_by_pinnacle.get(slug, [])
        reviews = self.review_by_pinnacle.get(slug, [])
        diffs = self.diffs_by_pinnacle.get(slug, [])
        contras = self.contra_by_pinnacle.get(slug, [])
        res_list = self.results_by_pinnacle.get(slug, [])

        nonstandard_axioms: list[str] = []
        for r in res_list:
            ax_row = self.axioms_by_no.get(r.get("no", ""))
            if ax_row:
                ax_set = {a.strip() for a in ax_row.get("axioms", "").split(",") if a.strip()}
                bad = sorted(ax_set - STANDARD_AXIOMS)
                if bad:
                    nonstandard_axioms.append(f"R{r.get('no')}:{','.join(bad)}")

        serious_faults = [
            f for f in faults
            if any(g in f.get("grade", "").lower() for g in ("critical", "major"))
        ]
        clean = (
            p.get("definitions_checked", "").strip().lower() == "yes"
            and p.get("stated_without_proof", "0").strip() in ("", "0")
            and not p.get("lean_contradicts_our_reading", "").strip()
            and not faults
            and not reviews
            and not diffs
            and not contras
            and not nonstandard_axioms
        )
        return {
            "pinnacle": slug,
            "title": self.titles.get(slug, ""),
            "definitions_checked": p.get("definitions_checked", ""),
            "results_count": len(res_list),
            "stated_without_proof": p.get("stated_without_proof", "0"),
            "faults_total": len(faults),
            "faults_serious": len(serious_faults),
            "under_review": len(reviews),
            "open_differences": len(diffs),
            "lean_contradictions": len(contras),
            "nonstandard_axioms": nonstandard_axioms,
            "zero_fault_clean": clean,
        }

    def summary(self) -> dict[str, object]:
        grades = Counter(r.get("grade", "").strip() for r in self.known_faults)
        statuses = Counter(r.get("status", "").strip() for r in self.results)
        clean_pinnacles = sum(1 for s in self.pinnacle_by_slug if self.pinnacle_gate(s)["zero_fault_clean"])
        bad_axioms = []
        for r in self.axioms_rows:
            ax_set = {a.strip() for a in r.get("axioms", "").split(",") if a.strip()}
            extra = sorted(ax_set - STANDARD_AXIOMS)
            if extra:
                bad_axioms.append({"no": r.get("no"), "lean_name": r.get("lean_name"), "extra": extra})
        return {
            "pinnacles_total": len(self.pinnacle_by_slug),
            "pinnacles_zero_fault_clean": clean_pinnacles,
            "results_total": len(self.results),
            "results_by_status": dict(statuses),
            "axioms_checked": len(self.axioms_rows),
            "axioms_nonstandard": len(bad_axioms),
            "known_faults_total": len(self.known_faults),
            "known_faults_by_grade": dict(grades),
            "definitions_under_review": len(self.under_review),
            "openly_stated_differences": len(self.open_diffs),
            "claims_lean_contradicts": len(self.contradictions),
            "left_out_parts": len(self.left_out),
        }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Query quantum-topology pinnacles, audits, and Lean base rings.")
    parser.add_argument("--repo", default=str(Path(__file__).resolve().parent.parent), help="Repository root path")
    parser.add_argument("--summary", action="store_true", help="Print repository-wide summary statistics")
    parser.add_argument("--pinnacle", help="Show full zero-fault dossier for a single pinnacle slug")
    parser.add_argument("--search", help="Case-insensitive regex across pinnacle slugs, titles, result names, Lean names, and target text")
    parser.add_argument("--clean-only", action="store_true", help="Filter to zero-fault clean pinnacles only")
    parser.add_argument("--base-ring", action="store_true", help="Inspect referenced Statements.lean files for CommRing vs Field/Complex/Real/Rat")
    parser.add_argument("--limit", type=int, default=40, help="Maximum matching results to display (default: 40)")
    parser.add_argument("--json", action="store_true", help="Emit JSON output")
    args = parser.parse_args(argv)

    idx = CorpusIndex(Path(args.repo))

    if args.summary or (not args.pinnacle and not args.search):
        s = idx.summary()
        if args.json:
            print(json.dumps(s, indent=2))
        else:
            print("Quantum Topology in Lean — Harness Summary")
            print("=" * 46)
            for k, v in s.items():
                print(f"  {k:28s}: {v}")
        if not args.pinnacle and not args.search:
            return 0

    if args.pinnacle:
        slug = args.pinnacle.strip()
        if slug not in idx.pinnacle_by_slug:
            print(f"Error: unknown pinnacle slug {slug!r}", file=sys.stderr)
            return 1
        gate = idx.pinnacle_gate(slug)
        res_out = []
        for r in idx.results_by_pinnacle.get(slug, []):
            ax_row = idx.axioms_by_no.get(r.get("no", ""), {})
            item: dict[str, object] = {
                "no": r.get("no"),
                "name": r.get("name"),
                "status": r.get("status"),
                "lean_name": r.get("lean_name"),
                "statement_file": r.get("statement_file"),
                "proof_file": r.get("proof_file"),
                "check_file": r.get("check_file"),
                "axioms": ax_row.get("axioms", ""),
            }
            if args.base_ring:
                item["base_ring"] = classify_base_ring(idx.root, r.get("statement_file", ""))
            res_out.append(item)
        payload = {
            "gate": gate,
            "faults": idx.faults_by_pinnacle.get(slug, []),
            "under_review": idx.review_by_pinnacle.get(slug, []),
            "open_differences": idx.diffs_by_pinnacle.get(slug, []),
            "contradictions": idx.contra_by_pinnacle.get(slug, []),
            "results": res_out,
        }
        if args.json:
            print(json.dumps(payload, indent=2))
        else:
            print(f"Pinnacle: {slug}  ({gate['title']})")
            print(f"  Zero-fault clean: {gate['zero_fault_clean']} | defs_checked={gate['definitions_checked']} | results={gate['results_count']} | faults={gate['faults_total']} (serious={gate['faults_serious']}) | diffs={gate['open_differences']} | contra={gate['lean_contradictions']}")
            for r in res_out:
                br = ""
                if args.base_ring and isinstance(r.get("base_ring"), dict):
                    b = r["base_ring"]
                    br = f" | ring={b['tags']} commring_ready={b['commring_ready']}"
                print(f"  - R{r['no']} [{r['status']}] {r['lean_name']} ({r['statement_file']}){br}")
        return 0

    if args.search:
        rx = re.compile(args.search, re.IGNORECASE)
        matches = []
        for r in idx.results:
            slugs = [s for s in re.split(r"[;,\s]+", r.get("pinnacles", "").strip()) if s]
            titles = " ".join(idx.titles.get(s, "") for s in slugs)
            haystack = " ".join([
                r.get("pinnacles", ""),
                titles,
                r.get("name", ""),
                r.get("lean_name", ""),
                r.get("statement_file", ""),
                r.get("target_text", ""),
            ])
            if not rx.search(haystack):
                continue
            gates = [idx.pinnacle_gate(s) for s in slugs if s in idx.pinnacle_by_slug]
            clean = bool(gates) and all(g["zero_fault_clean"] for g in gates)
            if args.clean_only and not clean:
                continue
            item = {
                "no": r.get("no"),
                "pinnacles": slugs,
                "status": r.get("status"),
                "lean_name": r.get("lean_name"),
                "name": r.get("name"),
                "statement_file": r.get("statement_file"),
                "check_file": r.get("check_file"),
                "zero_fault_clean": clean,
            }
            if args.base_ring:
                item["base_ring"] = classify_base_ring(idx.root, r.get("statement_file", ""))
            matches.append(item)
            if len(matches) >= args.limit:
                break

        if args.json:
            print(json.dumps({"query": args.search, "count": len(matches), "matches": matches}, indent=2))
        else:
            print(f"Matches for /{args.search}/ (clean_only={args.clean_only}, showing {len(matches)}):")
            for m in matches:
                br = ""
                if args.base_ring and isinstance(m.get("base_ring"), dict):
                    b = m["base_ring"]
                    br = f" | tags={','.join(b['tags'])} commring_ready={b['commring_ready']}"
                print(f"  R{m['no']:>4s} [{'CLEAN' if m['zero_fault_clean'] else 'AUDIT'}] {','.join(m['pinnacles'])} :: {m['lean_name']} — {m['name']}{br}")
        return 0

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
