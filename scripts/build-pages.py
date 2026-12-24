#!/usr/bin/env python3
"""Stage a self-contained static GitHub Pages bundle for litlfred/quantum-topology.

Copies static web assets (`wiki/`, `browse/`, `third_party/`, `pinnacles/`,
`audit/`, `docs/`, and root documentation) into `--out` (default: `_site/`),
leaving all tracked upstream files untouched.

Key behaviors:
  - Emits `.nojekyll` at site root so GitHub Pages serves every asset verbatim.
  - Generates a root `index.html` portal and `data.html` table/doc index using
    live counts read directly from `pinnacles/*.csv` and `audit/*.csv`.
  - Rewrites relative `../library/...` and `../../library/...` links inside
    staged `browse/` HTML files to GitHub's syntax-highlighted viewer
    (`https://github.com/<owner>/<repo>/blob/<branch>/library/...`) so every
    Lean source link works online even though the 4.7 GB `library/` tree is
    excluded from the 1 GB GitHub Pages bundle.
  - Enforces a strict size ceiling (`--max-mb`, default 950 MB) below GitHub
    Pages' 1 GB limit.

Zero external dependencies (Python 3 stdlib only). Safe to run with `python3 -I`.
"""
from __future__ import annotations

import argparse
import csv
import html
import os
import shutil
import sys
from pathlib import Path

ROOT_DOCS = [
    "README.md",
    "STANDARD.md",
    "BIBLIOGRAPHY.md",
    "ATTRIBUTION.md",
    "NOTICE",
    "LICENSE",
    "LICENSE-CC-BY-4.0",
    "AGENTS.md",
    "HARNESS.md",
]

COPY_DIRS_VERBATIM = [
    "wiki",
    "third_party",
    "pinnacles",
    "audit",
    "docs",
]


def count_csv_rows(path: Path) -> int:
    if not path.exists():
        return 0
    with path.open("r", encoding="utf-8", newline="") as fh:
        return sum(1 for _ in csv.DictReader(fh))


def count_proved_pinnacles(path: Path) -> tuple[int, int, int]:
    """Return (total, fully_proved_no_conjecture_no_contra, with_contra)."""
    if not path.exists():
        return 0, 0, 0
    total = proved = contra = 0
    with path.open("r", encoding="utf-8", newline="") as fh:
        for row in csv.DictReader(fh):
            if not row.get("pinnacle"):
                continue
            total += 1
            has_contra = bool(row.get("lean_contradicts_our_reading", "").strip())
            unproved = row.get("stated_without_proof", "0").strip() not in ("", "0")
            if has_contra:
                contra += 1
            elif not unproved:
                proved += 1
    return total, proved, contra


def copy_tree_verbatim(src: Path, dst: Path, hardlink: bool) -> tuple[int, int]:
    """Copy a directory tree, returning (file_count, total_bytes)."""
    files = 0
    total_bytes = 0
    for root, dirs, filenames in os.walk(src):
        rel = Path(root).relative_to(src)
        target_dir = dst / rel
        target_dir.mkdir(parents=True, exist_ok=True)
        for name in filenames:
            sfile = Path(root) / name
            dfile = target_dir / name
            if hardlink:
                try:
                    os.link(sfile, dfile)
                except OSError:
                    shutil.copy2(sfile, dfile)
            else:
                shutil.copy2(sfile, dfile)
            files += 1
            total_bytes += sfile.stat().st_size
    return files, total_bytes


def stage_browse_with_github_links(src: Path, dst: Path, github_lib_url: str, hardlink: bool) -> tuple[int, int, int]:
    """Stage browse/, rewriting relative library/ hrefs in HTML files to GitHub."""
    files = 0
    total_bytes = 0
    rewritten_files = 0
    lib_prefix = github_lib_url.rstrip("/") + "/"
    repl_one = (b'href="../library/', f'href="{lib_prefix}'.encode("utf-8"))
    repl_two = (b'href="../../library/', f'href="{lib_prefix}'.encode("utf-8"))

    for root, dirs, filenames in os.walk(src):
        rel = Path(root).relative_to(src)
        target_dir = dst / rel
        target_dir.mkdir(parents=True, exist_ok=True)
        for name in filenames:
            sfile = Path(root) / name
            dfile = target_dir / name
            if name.endswith(".html"):
                raw = sfile.read_bytes()
                if b"library/" in raw:
                    updated = raw.replace(repl_two[0], repl_two[1]).replace(repl_one[0], repl_one[1])
                    dfile.write_bytes(updated)
                    if updated != raw:
                        rewritten_files += 1
                    total_bytes += len(updated)
                else:
                    if hardlink:
                        try:
                            os.link(sfile, dfile)
                        except OSError:
                            shutil.copy2(sfile, dfile)
                    else:
                        shutil.copy2(sfile, dfile)
                    total_bytes += len(raw)
            else:
                if hardlink:
                    try:
                        os.link(sfile, dfile)
                    except OSError:
                        shutil.copy2(sfile, dfile)
                else:
                    shutil.copy2(sfile, dfile)
                total_bytes += sfile.stat().st_size
            files += 1
    return files, total_bytes, rewritten_files


def human_size(num_bytes: int) -> str:
    units = ("B", "KB", "MB", "GB")
    size = float(num_bytes)
    for u in units:
        if size < 1024.0 or u == units[-1]:
            return f"{size:.1f} {u}" if u != "B" else f"{int(size)} B"
        size /= 1024.0
    return f"{num_bytes} B"


def render_data_index(repo_root: Path, github_repo_url: str) -> str:
    sections: list[str] = []
    for title, subdir in [("Pinnacle Index Tables (`pinnacles/`)", "pinnacles"), ("Audit Tables (`audit/`)", "audit")]:
        rows_html = []
        folder = repo_root / subdir
        if folder.exists():
            for p in sorted(folder.iterdir()):
                if not p.is_file():
                    continue
                rel = f"{subdir}/{p.name}"
                sz = human_size(p.stat().st_size)
                rows_html.append(
                    f'<tr><td><a href="{html.escape(rel)}"><code>{html.escape(rel)}</code></a></td>'
                    f'<td class="r">{sz}</td></tr>'
                )
        sections.append(
            f"<section><h2>{html.escape(title)}</h2>"
            f'<table><thead><tr><th>File</th><th class="r">Size</th></tr></thead>'
            f'<tbody>{"".join(rows_html)}</tbody></table></section>'
        )

    doc_rows = []
    for doc in ["docs/conventions.md", *ROOT_DOCS]:
        p = repo_root / doc
        if p.exists():
            sz = human_size(p.stat().st_size)
            doc_rows.append(
                f'<tr><td><a href="{html.escape(doc)}"><code>{html.escape(doc)}</code></a></td>'
                f'<td class="r">{sz}</td></tr>'
            )
    sections.append(
        "<section><h2>Documentation &amp; Harness Guides</h2>"
        '<table><thead><tr><th>File</th><th class="r">Size</th></tr></thead>'
        f'<tbody>{"".join(doc_rows)}</tbody></table></section>'
    )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Data &amp; Audit Tables — Quantum Topology in Lean</title>
<style>
:root{{--paper:#f8f6ee;--sheet:#fffdf6;--ink:#20242c;--pencil:#626978;--rule:#c5cfe2;--blue:#1d3f95;
  --serif:"Old Standard TT","Iowan Old Style","Palatino Linotype",Palatino,Georgia,serif;
  --mono:"JetBrains Mono",ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;}}
@media (prefers-color-scheme:dark){{:root{{--paper:#1a2220;--sheet:#212b28;--ink:#ebe8dc;--pencil:#a4ad9f;--rule:#3b4b46;--blue:#a8c8f4;color-scheme:dark}}}}
*{{box-sizing:border-box}}
body{{margin:0;background:var(--paper);color:var(--ink);font:18px/1.6 var(--serif)}}
a{{color:var(--blue);text-decoration-thickness:1px;text-underline-offset:.16em}}
header{{position:sticky;top:0;background:var(--paper);border-bottom:3px double var(--rule);padding:.7rem max(18px,4vw);display:flex;flex-wrap:wrap;gap:.5rem 1.4rem;align-items:center}}
header .brand{{font:italic 1.2rem/1.2 var(--serif);color:var(--ink);text-decoration:none;margin-right:auto}}
main,footer{{max-width:54rem;margin:0 auto;padding:1.4rem max(18px,4vw)}}
h1{{font:400 2rem/1.2 var(--serif);margin:.4rem 0 .6rem}}
h2{{font:400 1.35rem/1.25 var(--serif);margin:2rem 0 .6rem;padding-bottom:.2rem;border-bottom:1px solid var(--rule)}}
table{{width:100%;border-collapse:collapse;background:var(--sheet);border-top:2px solid var(--ink);border-bottom:2px solid var(--ink);font:.95rem/1.45 var(--serif)}}
th,td{{padding:.45rem .8rem;text-align:left;border-bottom:1px dotted var(--rule)}}
th{{font-style:italic;font-weight:400;border-bottom:1px solid var(--ink)}}
td.r,th.r{{text-align:right;white-space:nowrap;font-variant-numeric:tabular-nums}}
code{{font:.85em var(--mono)}}
footer{{margin-top:2.5rem;border-top:1px solid var(--rule);color:var(--pencil);font-size:.9rem}}
</style>
</head>
<body>
<header>
  <a class="brand" href="index.html">Quantum Topology in Lean</a>
  <a href="wiki/index.html">Pinnacle Wiki</a>
  <a href="browse/index.html">Formal Browser</a>
  <a href="browse/claims-lean-contradicts.html">Lean Contradictions</a>
  <a href="{html.escape(github_repo_url)}">GitHub Repository</a>
</header>
<main>
  <h1>Data, Audit Tables &amp; Harness Guides</h1>
  <p>Direct downloads for all pinnacle index CSVs, audit tables, conventions, and harness documentation. Lean 4 source files (356,343 files in <code>library/</code>) are browsed directly on <a href="{html.escape(github_repo_url)}/tree/main/library">GitHub</a>.</p>
  {"".join(sections)}
</main>
<footer>Code licensed under Apache 2.0; English text, wiki, browse pages, and tables licensed under CC BY 4.0. Copyright 2026 Anthropic PBC.</footer>
</body>
</html>
"""


def render_root_portal(stats: dict[str, int], github_repo_url: str) -> str:
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Quantum Topology in Lean — Wiki, Browser &amp; Audit Portal</title>
<style>
:root{{--paper:#f8f6ee;--sheet:#fffdf6;--ink:#20242c;--pencil:#626978;--rule:#c5cfe2;--blue:#1d3f95;--teal:#236c68;--amber:#8a5a00;
  --serif:"Old Standard TT","Iowan Old Style","Palatino Linotype",Palatino,Georgia,serif;
  --mono:"JetBrains Mono",ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;}}
@media (prefers-color-scheme:dark){{:root{{--paper:#1a2220;--sheet:#212b28;--ink:#ebe8dc;--pencil:#a4ad9f;--rule:#3b4b46;--blue:#a8c8f4;--teal:#6ec6c0;--amber:#e5b763;color-scheme:dark}}}}
*{{box-sizing:border-box}}
body{{margin:0;background:var(--paper);color:var(--ink);font:18.5px/1.6 var(--serif);text-rendering:optimizeLegibility}}
a{{color:var(--blue);text-decoration-thickness:1px;text-underline-offset:.16em}}
.top{{position:sticky;top:0;z-index:10;background:var(--paper);border-bottom:3px double var(--rule);padding:.7rem max(18px,4vw);display:flex;flex-wrap:wrap;gap:.5rem 1.4rem;align-items:center}}
.top .brand{{font:italic 1.25rem/1.2 var(--serif);color:var(--ink);text-decoration:none;margin-right:auto}}
.top nav{{display:flex;flex-wrap:wrap;gap:.4rem 1.2rem;font-size:.96rem}}
main,footer{{max-width:58rem;margin:0 auto;padding:1.8rem max(18px,4vw)}}
.hero{{text-align:center;padding:1.2rem 0 2rem;border-bottom:3px double var(--rule)}}
.hero h1{{font:400 clamp(2.2rem,5.5vw,3.4rem)/1.12 var(--serif);margin:0 0 .4rem;text-wrap:balance}}
.hero .subtitle{{font:italic 1.2rem/1.45 var(--serif);color:var(--pencil);max-width:40rem;margin:.3rem auto 1.2rem}}
.stats{{display:grid;grid-template-columns:repeat(auto-fit,minmax(10.5rem,1fr));gap:.8rem;margin:1.5rem 0 0;text-align:left}}
.stat{{background:var(--sheet);border:1px solid var(--rule);padding:.75rem .95rem}}
.stat .num{{display:block;font:400 1.65rem/1.15 var(--serif);font-variant-numeric:tabular-nums;color:var(--ink)}}
.stat .lbl{{display:block;font:italic .88rem/1.3 var(--serif);color:var(--pencil);margin-top:.15rem}}
.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(16.5rem,1fr));gap:1.1rem;margin:2rem 0}}
.card{{background:var(--sheet);border:1px solid var(--rule);padding:1.2rem 1.25rem;display:flex;flex-direction:column;gap:.45rem}}
.card h2{{font:400 1.3rem/1.25 var(--serif);margin:0}}
.card p{{margin:0;font-size:.96rem;color:var(--pencil);flex:1}}
.card .links{{display:flex;flex-wrap:wrap;gap:.45rem 1rem;margin-top:.55rem;font-size:.94rem}}
.card .cta{{font-weight:700}}
.note{{background:var(--sheet);border-left:3px solid var(--blue);padding:.9rem 1.15rem;margin:1.8rem 0;font-size:.95rem}}
code{{font:.84em var(--mono)}}
footer{{margin-top:2rem;border-top:1px solid var(--rule);color:var(--pencil);font-size:.88rem}}
</style>
</head>
<body>
<header class="top">
  <a class="brand" href="index.html">Quantum Topology in Lean</a>
  <nav>
    <a href="wiki/index.html">Pinnacle Wiki</a>
    <a href="browse/index.html">Formal Browser</a>
    <a href="browse/dictionary.html">Dictionary</a>
    <a href="browse/claims-lean-contradicts.html">Lean Contradictions</a>
    <a href="data.html">CSV &amp; Audits</a>
    <a href="{html.escape(github_repo_url)}">GitHub</a>
  </nav>
</header>

<main>
  <section class="hero">
    <h1>Quantum Topology in Lean</h1>
    <p class="subtitle">A formal Lean 4 library of knots, braids, 3- and 4-manifolds, quantum groups, tensor categories, topological field theories, and topological phases.</p>
    <div class="stats">
      <div class="stat"><span class="num">{stats['pinnacles']:,}</span><span class="lbl">tracked pinnacles ({stats['pinnacles_proved']:,} proved without open conjectures)</span></div>
      <div class="stat"><span class="num">{stats['results']:,}</span><span class="lbl">indexed formal results ({stats['axioms']:,} axiom checks)</span></div>
      <div class="stat"><span class="num">{stats['definitions']:,}</span><span class="lbl">formal definitions indexed in browser</span></div>
      <div class="stat"><span class="num">{stats['contradictions']:,}</span><span class="lbl">published claims contradicted under formal reading</span></div>
    </div>
  </section>

  <section class="grid" aria-label="Primary entry points">
    <article class="card">
      <h2><a href="wiki/index.html">Pinnacle Wiki &amp; Papers</a></h2>
      <p>Expository encyclopedia covering all 421 pinnacles in English, with statements, proof outlines, background books, full papers, and local MathJax rendering.</p>
      <div class="links">
        <a class="cta" href="wiki/index.html">Open Pinnacle Wiki &rarr;</a>
        <a href="wiki/index.html#pinnacles">All Pinnacles</a>
        <a href="wiki/index.html#papers">Papers</a>
      </div>
    </article>

    <article class="card">
      <h2><a href="browse/index.html">Formal Browser &amp; Dictionary</a></h2>
      <p>Searchable index of every formal result, definition, literature source, and audit grade. Every Lean source link opens directly in GitHub&rsquo;s Lean viewer.</p>
      <div class="links">
        <a class="cta" href="browse/index.html">Open Browser &rarr;</a>
        <a href="browse/dictionary.html">Dictionary</a>
        <a href="browse/sources.html">Sources</a>
      </div>
    </article>

    <article class="card">
      <h2><a href="browse/claims-lean-contradicts.html">Claims Lean Contradicts</a></h2>
      <p>Published claims, conjectures, and printed formulas contradicted by a verified Lean theorem under the library&rsquo;s formal reading.</p>
      <div class="links">
        <a class="cta" href="browse/claims-lean-contradicts.html">Inspect {stats['contradictions']} Claims &rarr;</a>
        <a href="pinnacles/claims-lean-contradicts.csv">CSV</a>
      </div>
    </article>

    <article class="card">
      <h2><a href="data.html">Audit Tables, CSVs &amp; Harness</a></h2>
      <p>Machine-readable pinnacle indices, axiom prints, known-fault logs ({stats['known_faults']} entries), conventions, and reuse/porting harness guides.</p>
      <div class="links">
        <a class="cta" href="data.html">Browse Tables &rarr;</a>
        <a href="HARNESS.md">HARNESS.md</a>
        <a href="AGENTS.md">AGENTS.md</a>
        <a href="STANDARD.md">STANDARD.md</a>
      </div>
    </article>
  </section>

  <div class="note">
    <strong>Source code &amp; verification:</strong> All 356,343 Lean 4 files (Lean 4.33.1 / Mathlib v4.33.1) live in <a href="{html.escape(github_repo_url)}/tree/main/library"><code>library/</code> on GitHub</a>. Where the English exposition and the Lean code disagree, the Lean code counts. Check <code>pinnacles/axioms.csv</code> and <code>audit/known-faults.csv</code> (or run <code>scripts/query_pinnacles.py</code>) before reusing any declaration.
  </div>
</main>

<footer>
  Maintained upstream by David Jordan and Shayne Longpre (Copyright 2026 Anthropic PBC). Code licensed under <a href="LICENSE">Apache 2.0</a>; text, wiki, browser, and tables under <a href="LICENSE-CC-BY-4.0">CC BY 4.0</a>. See <a href="NOTICE">NOTICE</a> and <a href="ATTRIBUTION.md">ATTRIBUTION.md</a>.
</footer>
</body>
</html>
"""


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build static GitHub Pages bundle for litlfred/quantum-topology.")
    parser.add_argument("--repo", default=str(Path(__file__).resolve().parent.parent), help="Repository root")
    parser.add_argument("--out", default="_site", help="Output directory (default: _site)")
    parser.add_argument("--github-repo", default="https://github.com/litlfred/quantum-topology", help="GitHub repository URL")
    parser.add_argument("--branch", default="main", help="Git branch for rewritten library/ links")
    parser.add_argument("--hardlink", action="store_true", help="Use hardlinks for unmodified files (fast local staging)")
    parser.add_argument("--max-mb", type=float, default=950.0, help="Hard size cap in MiB (default: 950)")
    args = parser.parse_args(argv)

    repo_root = Path(args.repo).resolve()
    out_dir = Path(args.out)
    if not out_dir.is_absolute():
        out_dir = repo_root / out_dir

    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    # 1. Disable Jekyll processing
    (out_dir / ".nojekyll").write_text("", encoding="utf-8")

    total_files = 1
    total_bytes = 0

    # 2. Copy verbatim web directories
    for dname in COPY_DIRS_VERBATIM:
        src = repo_root / dname
        if not src.exists():
            print(f"Warning: skipping missing directory {dname}", file=sys.stderr)
            continue
        nf, nb = copy_tree_verbatim(src, out_dir / dname, hardlink=args.hardlink)
        total_files += nf
        total_bytes += nb
        print(f"  staged {dname:14s}: {nf:6d} files  ({human_size(nb)})")

    # 3. Stage browse/ with relative library/ links rewritten to GitHub blob viewer
    browse_src = repo_root / "browse"
    if browse_src.exists():
        gh_lib = f"{args.github_repo.rstrip('/')}/blob/{args.branch}/library"
        nf, nb, rew = stage_browse_with_github_links(browse_src, out_dir / "browse", gh_lib, hardlink=args.hardlink)
        total_files += nf
        total_bytes += nb
        print(f"  staged {'browse':14s}: {nf:6d} files  ({human_size(nb)}, {rew} HTML files rewritten -> GitHub library/)")

    # 4. Copy root documentation
    doc_files = 0
    doc_bytes = 0
    for name in ROOT_DOCS:
        sfile = repo_root / name
        if sfile.exists():
            shutil.copy2(sfile, out_dir / name)
            doc_files += 1
            doc_bytes += sfile.stat().st_size
    total_files += doc_files
    total_bytes += doc_bytes

    # 5. Generate root index.html and data.html
    pin_total, pin_proved, _ = count_proved_pinnacles(repo_root / "pinnacles" / "pinnacles.csv")
    stats = {
        "pinnacles": pin_total,
        "pinnacles_proved": pin_proved,
        "results": count_csv_rows(repo_root / "pinnacles" / "results.csv"),
        "axioms": count_csv_rows(repo_root / "pinnacles" / "axioms.csv"),
        "definitions": count_csv_rows(repo_root / "pinnacles" / "definitions.csv"),
        "contradictions": count_csv_rows(repo_root / "pinnacles" / "claims-lean-contradicts.csv"),
        "known_faults": count_csv_rows(repo_root / "audit" / "known-faults.csv"),
    }
    index_html = render_root_portal(stats, args.github_repo)
    data_html = render_data_index(repo_root, args.github_repo)
    (out_dir / "index.html").write_text(index_html, encoding="utf-8")
    (out_dir / "data.html").write_text(data_html, encoding="utf-8")
    total_files += 2
    total_bytes += len(index_html.encode("utf-8")) + len(data_html.encode("utf-8"))

    size_mb = total_bytes / (1024 * 1024)
    print(f"TOTAL staged site: {total_files:,} files, {size_mb:.2f} MiB -> {out_dir}")

    # 6. Sanity assertions
    for must_exist in [
        ".nojekyll",
        "index.html",
        "data.html",
        "wiki/index.html",
        "browse/index.html",
        "browse/dictionary.html",
        "browse/claims-lean-contradicts.html",
        "third_party/mathjax/mathjax.js",
    ]:
        if not (out_dir / must_exist).exists():
            print(f"ERROR: required staged file missing: {must_exist}", file=sys.stderr)
            return 1

    if size_mb > args.max_mb:
        print(f"ERROR: staged site ({size_mb:.2f} MiB) exceeds safety ceiling ({args.max_mb:.1f} MiB)", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
