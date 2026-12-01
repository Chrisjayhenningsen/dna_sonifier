#!/usr/bin/env python3
"""Build the Molsoni Resonator from its source template.

One source, two targets:

  resonator.html          page body only, no <!doctype>/<html>/<head>.
                          Publish THIS as a claude.ai Artifact -- the viewer
                          wraps it in a document skeleton at publish time, so
                          a skeleton here would end up nested.

  molsoni-resonator.html  a complete standalone document. Open it directly
                          from disk, serve it locally, or upload it to a
                          static host such as GitHub Pages.

The two differ only by that wrapper. The page detects at runtime which world
it is in (window.claude present or not) and picks the download route that
exists there, so the same code works both ways.

Usage:
    python build.py                       # build both into the current folder
    python build.py --outdir dist
    python build.py --source page.html --spectra spectra.json --cds faah_cds.txt
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

SPECTRA_MARKER = "/*__SPECTRA__*/null"
CDS_MARKER = '/*__CDS__*/""'

# What the claude.ai viewer wraps a published page in. Mirrored here so the
# standalone file renders identically instead of falling into quirks mode.
SKELETON_HEAD = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<style>
:root{color-scheme:light;padding-top:env(safe-area-inset-top,0px);padding-bottom:env(safe-area-inset-bottom,0px)}
body{margin:0;font:14px system-ui,-apple-system,sans-serif}
img{max-width:100%}
[hidden]{display:none!important}
</style>
</head>
<body>
"""
SKELETON_FOOT = "\n</body>\n</html>\n"


def build(source: Path, spectra: Path, cds: Path, outdir: Path) -> int:
    for p in (source, spectra, cds):
        if not p.is_file():
            print(f"ERROR: missing input {p}", file=sys.stderr)
            return 1

    html = source.read_text(encoding="utf-8")
    for marker in (SPECTRA_MARKER, CDS_MARKER):
        n = html.count(marker)
        if n != 1:
            print(f"ERROR: {source.name} has {n} copies of {marker!r}, expected exactly 1",
                  file=sys.stderr)
            return 1

    spectra_json = spectra.read_text(encoding="utf-8").strip()
    cds_text = cds.read_text(encoding="utf-8").strip()
    if not cds_text or any(c not in "ACGT" for c in cds_text):
        print(f"ERROR: {cds.name} must be plain ACGT with no header or line breaks",
              file=sys.stderr)
        return 1

    page = html.replace(SPECTRA_MARKER, spectra_json).replace(CDS_MARKER, f'"{cds_text}"')

    outdir.mkdir(parents=True, exist_ok=True)
    artifact = outdir / "resonator.html"
    standalone = outdir / "molsoni-resonator.html"
    artifact.write_text(page, encoding="utf-8")
    standalone.write_text(SKELETON_HEAD + page + SKELETON_FOOT, encoding="utf-8")

    print(f"{artifact}            {artifact.stat().st_size:>8,} bytes   (publish as an Artifact)")
    print(f"{standalone}  {standalone.stat().st_size:>8,} bytes   (open directly / host)")
    if standalone.stat().st_size > 16 * 1024 * 1024:
        print("WARNING: over the 16 MB Artifact limit", file=sys.stderr)
    return 0


def main() -> int:
    here = Path(__file__).resolve().parent
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--source", type=Path, default=here / "page.html")
    ap.add_argument("--spectra", type=Path, default=here / "spectra.json")
    ap.add_argument("--cds", type=Path, default=here / "faah_cds.txt",
                    help="plain ACGT sequence embedded as the page's default sample")
    ap.add_argument("--outdir", type=Path, default=here)
    a = ap.parse_args()
    return build(a.source, a.spectra, a.cds, a.outdir)


if __name__ == "__main__":
    raise SystemExit(main())
