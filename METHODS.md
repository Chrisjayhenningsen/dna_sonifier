# How the spectral data was computed

The panel ships 24 precomputed vibrational spectra. This is where they came
from, what was approximated, and what is known to be wrong with them. None of
it runs at play time — the quantum chemistry is done once, offline, and the
browser only reads the result.

## The claim, and its limit

Every frequency in `spectra.json` is a real physical property of a molecule,
obtained by solving for its electronic structure and differentiating the
energy. Nothing was tuned to sound good. The artistic choices live entirely in
the mapping from these numbers to audio, and each one is exposed as a labelled
control in the panel.

What that does **not** mean: these are not measurements. They are harmonic
frequencies from density functional theory on an isolated, gas-phase, capped
single residue. Several approximations below are known to be wrong in specific
ways, and where that matters it is stated.

## Level of theory

| | |
|---|---|
| Method | ωB97X-D |
| Basis set | 6-31+G(d,p) |
| Engine | Psi4 1.11 |
| Environment | gas phase (no solvent model) |
| Model system | N-acetyl-X-N′-methylamide, "Ac-X-NHMe" |
| Hessian | finite differences of analytic gradients |
| Scaling factor | 0.95 |

ωB97X-D is a range-separated hybrid with an empirical dispersion correction.
The `+` in the basis adds diffuse functions, which matter more for infrared
*intensities* than for band positions — and intensities drive the amplitudes
here, so they were worth paying for.

Psi4 computes analytic Hessians only for Hartree–Fock, so for DFT the Hessian
comes from finite differences of analytic gradients. That is the source of the
numerical noise discussed under *Imaginary frequencies*.

The 0.95 scaling factor corrects the systematic overestimate that harmonic
frequencies always carry, since a real potential well flattens at large
displacement while a parabola never does. No published factor exists for this
exact method and basis, so 0.95 was taken from adjacent literature values
(ωB97X-D/6-31G\* at 0.9501, and a ωB97X-D/6-31++G(d,p) fit at 0.950). It is
recorded in every residue's metadata.

## Why a capped residue

A free amino acid is not what sits in a protein. Forming a peptide bond
consumes the amine and the carboxyl and loses a water, so an isolated amino
acid's spectrum is dominated by terminal groups that do not exist in a chain.

Each residue was therefore computed as **Ac-X-NHMe**: an acetyl group on one
side, an N-methylamide on the other, giving the residue a realistic peptide
environment on both flanks. The caps contribute their own vibrations, so modes
dominated (>50%) by the caps' terminal methyl groups are dropped. Modes
belonging to the two amide groups are **kept** — those are real backbone.

## Protonation

Side chains were assigned their pH 7.4 state: Asp and Glu deprotonated,
Lys and Arg protonated, His/Cys/Tyr neutral, histidine in its ε tautomer.

**This then had to be worked around.** In gas phase there is no solvent to
screen a charge, so a charged side chain produces one mode of enormous
infrared intensity — lysine peaks at 2049 km/mol against a typical 300 — which
crushes every other mode below the selection threshold. Worse, the
deprotonated carboxylates hydrogen-bond the backbone N–H and drag it out of
position: glutamate has no N–H stretch anywhere in 3250–3600 cm⁻¹ and
aspartate's is pulled down to 3324 cm⁻¹.

So neutral variants of those four were computed separately — `D0`, `E0`, `K0`,
`R0`, with the carboxyls protonated, lysine as a free amine and arginine as a
neutral guanidine. The panel renders D/E/K/R from these by default and keeps
the charged files for comparison. Neither set is fabricated; it is a choice of
which calculation to believe, and in vacuum the neutral one behaves.

## Geometry — the honest part

The original intent was to fix each backbone at ideal α-helix angles
(φ = −57°, ψ = −47°). **That was abandoned**, because a constrained helix
geometry is a saddle point on the full energy surface rather than a minimum,
and would have produced imaginary frequencies throughout. Every residue was
instead optimised freely from a helical starting point.

The consequence is that the library is not one conformation. Final dihedrals,
recovered by re-extracting the optimised geometry from every log:

| basin | φ | ψ | residues |
|---|---|---|---|
| αR-like | −77 … −80 | −24 … −30 | F H W Y |
| αR, lower ψ | −103 … −111 | −40 … −51 | D E |
| C7eq / γ-turn | −82 … −85 | +66 … +80 | G D0 M P S T |
| extended / PPII-ish | −100 … −133 | +6 … +29 | A C E0 I K K0 L N Q R R0 V |

Four basins, and **not one residue sits at −57/−47**. This mostly affects
modes below about 600 cm⁻¹ and the backbone N–H position, which spans
3324–3572 cm⁻¹ across the library — about 124 cents, wide enough that the
backbone N–H will not couple sympathetically between residues in different
basins. The four aromatics span only 33 cents and do couple.

**Known metadata defect:** 18 of the 24 JSON files record
`phi_deg = -57.0, psi_deg = -47.0`, which was the *input*, not the applied
constraint. Only the six files written after the metadata fix carry honest
`phi_deg_start`/`phi_deg_final` pairs. The frequencies are unaffected; the
field is simply mislabelled. Verified by recomputing dihedrals from the
optimised geometries and checking against the four files that do record their
finals — they match exactly.

Side-chain rotamers: only the lowest-energy rotamer was computed. The
conformer search returns duplicates (no RMSD pruning), and Boltzmann averaging
over several rotamers is deferred.

## Imaginary frequencies

A negative eigenvalue of the Hessian means negative curvature — a direction in
which the energy *falls*, so the motion runs away exponentially instead of
oscillating. It is reported as a negative wavenumber but means an imaginary
frequency, and it signals a saddle point rather than a minimum.

A bug hid these for a while: the code cast Psi4's complex `omega` straight to
a float, so an imaginary mode became ≈0 and passed the check. Isoleucine
reached the library with a 48.6i mode before this was caught; it was
re-run and the old file moved to `superseded_imaginary/`.

The current rule: imaginary becomes a negative real; anything beyond
−10 cm⁻¹ triggers a geometry perturbation and re-optimisation, then a hard
failure if it persists; smaller values are tolerated as finite-difference
noise but recorded in the metadata as `imaginary_modes_tolerated_cm1`.

Two survive in the shipped library: tryptophan's lowest reads `0.00` (really
3.5i) and `E0`'s reads `−3.52`. Both have negligible intensity.
`make_spectra.py` discards every mode with frequency ≤ 0, so neither reaches
the browser — a zero would divide by zero in the decay rule and a negative
would give exponential growth.

## What each mode carries

For every surviving mode the panel receives four numbers:

- **frequency** in cm⁻¹, scaled
- **IR intensity** in km/mol — this is ∂μ/∂Q, how far the dipole moment shifts
  as the molecule moves along that mode. It sets how strongly the mode absorbs
  infrared light, and it drives the partial's amplitude.
- **backbone participation** and **side-chain participation** — the fraction
  of the mode's motion localised on each, computed by summing squared
  mass-weighted displacement components from the eigenvectors. Normal modes
  are delocalised, so no mode belongs to one atom; this is the honest way to
  ask "how much of this motion is backbone".

Mode-type classification (stretch / bend / torsion) is **not** implemented.
Every file records `type: "unclassified"`. Doing it means projecting each
normal coordinate back onto internal coordinates and asking which dominates.

## Cost

Roughly 26 hours of wall time for the last six residues on one workstation,
queued one job per residue so a crash costs a residue rather than the run.
Tryptophan is the expensive one at 36 atoms. Anharmonic corrections (VPT2)
would need about one Hessian per mode rather than one per molecule — plausibly
weeks — and were deferred.

## What is deliberately not modelled

- **Anharmonicity.** Everything is harmonic, so there is no pitch glide and no
  mode-to-mode energy exchange. Real vibrational lifetimes (1–10 ps) come from
  exactly that coupling, which is why the decay law in the panel is a musical
  construction rather than a computed quantity.
- **Solvent.** Gas phase. An implicit solvent model (PCM) was started and
  abandoned for cost; the neutral variants exist because of its absence.
- **The rest of the chain.** Each residue is computed alone with caps.
  Real adjacent peptide groups couple vibrationally — it is how infrared
  spectroscopists read secondary structure — and that coupling is approximated
  musically, by the sympathetic resonance control, not computed.
- **Raman.** Different selection rules, would make a good counter-voice, not
  computed.
- **Validation against experiment.** No systematic comparison against measured
  IR for these capped residues has been done. NIST has spectra for free amino
  acids, which are not the same model system.

## Reproducing it

The offline pipeline lives beside this panel: `render.py` and the `molsoni`
package (`geometry.py` builds the capped residues with RDKit, `qm.py` drives
Psi4 and extracts the modes, `run_all.py` queues the jobs). `make_spectra.py`
converts that output into the `spectra.json` the browser reads.
