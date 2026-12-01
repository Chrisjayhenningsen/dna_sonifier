#!/usr/bin/env python3
"""Slim the computed residue library down to what the browser panel needs.

Reads the per-residue JSON files produced by the Psi4 pipeline and writes one
compact spectra.json for build.py to embed in the page.

Per mode it keeps only [frequency_cm1, ir_km_mol, backbone_frac, sidechain_frac]
as a bare array, drops the unscaled frequency and the mode-type label, and
discards modes with frequency <= 0 (imaginary or finite-difference noise: they
have no period to transpose and would divide by zero in the decay rule).

That takes the library from a few hundred KB of pretty-printed JSON to about
40 KB, which is small enough to inline in the page so it needs no network.

Usage:
    python make_spectra.py --spectra-dir ../molsoni_data/spectra_gas
    python make_spectra.py --spectra-dir ../molsoni_data/spectra_gas --out spectra.json
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

# 20 canonical residues plus the neutral variants the renderer substitutes for
# the charged four in gas phase.
WANTED = set("ACDEFGHIKLMNPQRSTVWY") | {"D0", "E0", "K0", "R0"}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--spectra-dir", type=Path, required=True,
                    help="folder of <code>.json files from the QM pipeline")
    ap.add_argument("--out", type=Path, default=Path(__file__).resolve().parent / "spectra.json")
    a = ap.parse_args()

    if not a.spectra_dir.is_dir():
        print(f"ERROR: not a folder: {a.spectra_dir}", file=sys.stderr)
        return 1

    residues: dict[str, dict] = {}
    meta: dict[str, object] = {}
    dropped = 0

    for path in sorted(a.spectra_dir.glob("*.json")):
        code = path.stem
        if code not in WANTED:
            continue
        doc = json.loads(path.read_text(encoding="utf-8"))
        modes = []
        for m in doc.get("modes", []):
            f = m.get("frequency_cm1")
            if f is None or f <= 0:
                dropped += 1
                continue
            part = m.get("participation", {}) or {}
            modes.append([
                round(float(f), 2),
                round(float(m.get("ir_km_mol", 0.0)), 3),
                round(float(part.get("backbone", 0.0)), 3),
                round(float(part.get("sidechain", 0.0)), 3),
            ])
        if not modes:
            print(f"WARNING: {path.name} has no positive-frequency modes; skipped",
                  file=sys.stderr)
            continue
        residues[code] = {"n": len(modes), "m": modes}
        if not meta:
            md = doc.get("metadata", {}) or {}
            meta = {
                "method": f"{md.get('method','?')}/{md.get('basis','?')}",
                "engine": md.get("engine", "?"),
                "solvent": md.get("solvent", "?"),
                "scaling": md.get("scaling_factor", "?"),
                "capped": "N-acetyl-X-N'-methylamide",
            }

    missing = sorted(WANTED - set(residues))
    if missing:
        print(f"WARNING: no spectrum for {missing}", file=sys.stderr)

    a.out.write_text(json.dumps({"meta": meta, "residues": residues},
                                separators=(",", ":")), encoding="utf-8")
    print(f"{a.out}  {a.out.stat().st_size:,} bytes")
    print(f"  {len(residues)} residues, {sum(v['n'] for v in residues.values())} modes kept, "
          f"{dropped} non-positive dropped")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
