# Molsoni Resonator — browser panel

A control panel for the molecular sonification renderer. The quantum-computed
spectra are fixed; every artistic parameter is a knob, and each one explains
what physical quantity it represents and what decision brought it into hearing.

Everything runs client-side. No server, no network after load, and sequence
files are read in the browser and never uploaded.

## Files

| | |
|---|---|
| `page.html` | **the source.** Edit this, not the built output. Carries two build markers, `/*__SPECTRA__*/null` and `/*__CDS__*/""` |
| `spectra.json` | slimmed residue library, ~40 KB, inlined into the page at build time |
| `faah_cds.txt` | sample sequence (human FAAH CDS, from `NM_001441.3`) embedded as the default |
| `build.py` | builds both targets from `page.html` |
| `make_spectra.py` | regenerates `spectra.json` from the QM pipeline's output |

## Build

```
python build.py
```

Produces two files that differ only by a document wrapper:

- **`resonator.html`** — page body only. Publish this as a claude.ai Artifact;
  the viewer adds the `<!doctype>`/`<head>` skeleton itself, so including one
  would nest it.
- **`molsoni-resonator.html`** — a complete document. Open it straight from
  disk, serve it locally, or upload it to a static host.

The page checks at runtime whether `window.claude` exists and picks the export
route that works there: the mediated `downloads` capability inside the
claude.ai viewer (which blocks script-driven saves), or an ordinary Blob
download when standalone. Same code, both worlds.

## After recomputing spectra

```
python make_spectra.py --spectra-dir ../molsoni_data/spectra_gas
python build.py
```

## Hosting it

Any static host. For GitHub Pages: commit `molsoni-resonator.html` as
`index.html`, switch Pages on for the repo. No build step, no backend, no
configuration. Anonymous visitors get the full panel and working downloads.

## Testing locally

```
python -m http.server 8000
```

then open `http://localhost:8000/molsoni-resonator.html`. Opening the file
directly with `file://` also works; only the Google Fonts stylesheet fails
offline, and the fallback stack covers it.

## Known limits

- Audio needs one click before it starts. A browser rule, not the page.
- Export writes a **zip** containing the WAV plus a `settings.txt` recording
  every parameter and the equivalent `render.py` command. `wav` is not on the
  Artifact platform's allowlist of saveable extensions; `zip` is.
- The panel asks its AudioContext for 48 kHz so exports match `render.py`.
  A browser may refuse and supply its own rate; `settings.txt` records the
  real one and flags the mismatch.
- Long sequences are better rendered offline with `render.py`. Files over
  4 MB are declined with a message rather than hanging the tab.
- Tested in Chromium. Safari's Web Audio differs most, and is untested.

## Related

`render.py` and the `molsoni` package do the offline renders, overnight
batches and parameter sweeps. The panel's "Offline render command" card emits
the exact invocation for whatever you have dialled in, so the two stay in step.
