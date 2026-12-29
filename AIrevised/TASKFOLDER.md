# TASKFOLDER.md — Stage 1: Folder Restructuring Plan

This document defines the Stage 1 directory reorganization for `genpanellib_revise`. No original files outside `AIrevised\` are modified or deleted until you approve execution. Every legacy file, backup, run output, compiled binary, and original Tapenade 2.2.2 output is preserved under `snapshots\`.

## 1. Guiding Rules
- **Snapshot naming**: Use `snapshots\` (plural) for backups, historical runs, compiled artifacts, and discarded files.
- **Zero data loss**: Move (never delete) editor backups (`*~`), old `.pyd`/`.o`/`.pyc` binaries, EasyMesh scratch files, and unused code (`panelmodule.f90`).
- **AD provenance**: Preserve the original Tapenade 2.2.2 outputs intact alongside the new Tapenade 3.16 CLI outputs (both raw regenerated and manually patched variants, if any).
- **Stage 2 deferral**: Keep `scr2_doublet.py` in `scripts\` (or flag it for Stage 2 repair) and move `panelmodule.f90` to `snapshots\discarded\`. Converting a Fortran module via F2PY is deferred to Stage 2.

## 2. Proposed Target Layout

```text
genpanellib_revise/
├── AIrevised/                          # Revision planning & documentation (this folder)
│   ├── THEORY2CODE.md                  # Existing theory-to-code audit
│   ├── TASKFOLDER.md                   # Stage 1 folder plan (this file)
│   ├── TASKCODE.md                     # Stage 2 code revision plan
│   └── BUILD_MIGRATION.md              # Legacy distutils vs. Meson/F2PY build guide
├── paper/                              # Reference publication & page renders
│   ├── UHUK-2008-078.pdf
│   └── page_0.png ... page_13.png
├── src/                                # Active Fortran 90 sources
│   ├── line2d.f90
│   ├── panelgeometryaux.f90
│   ├── panelgeometry_d.f90
│   ├── sourcepanel2d.f90
│   ├── doubletpanel2d.f90
│   ├── vortexpanel2d.f90
│   ├── genass2d.f90
│   ├── superpose2d.f90
│   └── f2py_sig/                       # F2PY signature files (.pyf)
│       ├── genass2d.pyf
│       ├── genass2dmod.pyf
│       ├── superpose2d.pyf
│       └── superpose2dmod.pyf
├── scripts/                            # Active Python driver & utility scripts
│   ├── panellib.py
│   ├── easymesh.py
│   ├── plotforcemoment.py
│   ├── scr1.py
│   ├── scr2.py
│   ├── scr2_1.py
│   └── scr2_doublet.py                 # Byte-identical to scr2.py; fix deferred to Stage 2
├── tools/                              # External helper executables
│   └── easymesh_gcc2.exe
├── build/                              # Modern build configuration (Stage 2)
│   ├── meson.build
│   ├── build_all.ps1
│   └── legacy_bat/                     # Archived original .bat scripts (read-only reference)
│       ├── analyse_genass2d.bat
│       ├── analyse_superpose2d.bat
│       ├── make_line2d.bat
│       ├── make_panelkinds.bat
│       ├── make_genass2d.bat
│       └── make_superpose.bat
├── ad/                                 # Automatic Differentiation workspace
│   ├── tapenade_2.2.2_orig/            # Original AD_* directories moved intact
│   │   ├── AD_assgen2d/
│   │   ├── AD_doubletpanel/
│   │   ├── AD_line2d/
│   │   ├── AD_line2d_d/
│   │   ├── AD_sourcepanel/
│   │   ├── AD_superpose2d/
│   │   └── AD_vortexpanel/
│   ├── tapenade_3.16_raw/              # Fresh CLI output from Tapenade 3.16 (unmodified)
│   └── tapenade_3.16_mod/              # Patched/adapted Tapenade 3.16 output (if needed)
├── runs/                               # New Stage 2 verification runs go here
├── snapshots/                          # Immutable historical & discarded items
│   ├── backups/
│   │   └── set0/                       # Original *~ files (*.f90~, *.pyf~, *.msg~, *.bat~)
│   ├── runs/
│   │   └── set0/                       # run1_oscillating_sphere/, run2_oscillating_sphere/, run3/, run4/, forcemoment.dat
│   ├── compiled/
│   │   └── set0/                       # Original *.pyd, *.o, *.pyc, tmp/
│   ├── easymesh_scratch/
│   │   └── set0/                       # easymesh.d, easymesh.e, easymesh.n, easymesh.s
│   └── discarded/
│       └── panelmodule.f90             # Unused legacy module (review F2PY module wrapping in Stage 2)
└── SPEC.md                             # Original specification document
```

## 3. File-by-File Move Mapping

| Current Path | Target Path | Rationale |
|---|---|---|
| `line2d.f90`, `panelgeometryaux.f90`, `panelgeometry_d.f90`, `sourcepanel2d.f90`, `doubletpanel2d.f90`, `vortexpanel2d.f90`, `genass2d.f90`, `superpose2d.f90` | `src\` | Separate active Fortran sources from scripts and outputs |
| `genass2d.pyf`, `genass2dmod.pyf`, `superpose2d.pyf`, `superpose2dmod.pyf` | `src\f2py_sig\` | Keep F2PY signature files alongside Fortran sources |
| `panellib.py`, `easymesh.py`, `plotforcemoment.py`, `scr1.py`, `scr2.py`, `scr2_1.py`, `scr2_doublet.py` | `scripts\` | Group Python drivers/utilities (`scr2_doublet.py` kept for Stage 2 repair) |
| `easymesh_gcc2.exe` | `tools\` | Isolate external mesh binary |
| `analyse_*.bat`, `make_*.bat` | `build\legacy_bat\` | Preserve legacy `distutils`/MinGW build commands verbatim |
| `AD_assgen2d/`, `AD_doubletpanel/`, `AD_line2d/`, `AD_line2d_d/`, `AD_sourcepanel/`, `AD_superpose2d/`, `AD_vortexpanel/` | `ad\tapenade_2.2.2_orig\` | Keep original AD artifacts untouched for diffing against Tapenade 3.16 |
| `*.f90~`, `*.pyf~`, `*.msg~`, `*.bat~` | `snapshots\backups\set0\` | Clear backup clutter from root without deleting |
| `run1_oscillating_sphere/`, `run2_oscillating_sphere/`, `run3/`, `run4/`, `forcemoment.dat` | `snapshots\runs\set0\` | Archive baseline simulation outputs |
| `*.pyd`, `*.o`, `*.pyc`, `tmp/` | `snapshots\compiled\set0\` | Archive legacy compiled binaries and build temp dir |
| `easymesh.d`, `easymesh.e`, `easymesh.n`, `easymesh.s` | `snapshots\easymesh_scratch\set0\` | Archive transient mesh artifacts |
| `panelmodule.f90` | `snapshots\discarded\` | Unused module; evaluate Fortran module F2PY wrapping in Stage 2 |
| `.venv/` | Leave in place (or archive to `snapshots\venv_old\` after confirming `C:\PF\anaconda3`) | Do not delete until new Anaconda + Meson build is verified |
| `paper/`, `AIrevised/`, `SPEC.md`, `.git/` | Unchanged in place | Keep reference docs and version control intact |

## 4. Stage 1 Execution Checklist
- [ ] Review and approve the target directory tree and move mapping above.
- [ ] Create a baseline git commit or tag (recommended) before moving files.
- [ ] Create target directories (`src\`, `src\f2py_sig\`, `scripts\`, `tools\`, `build\legacy_bat\`, `ad\tapenade_2.2.2_orig\`, `ad\tapenade_3.16_raw\`, `ad\tapenade_3.16_mod\`, `runs\`, `snapshots\backups\set0\`, `snapshots\runs\set0\`, `snapshots\compiled\set0\`, `snapshots\easymesh_scratch\set0\`, `snapshots\discarded\`).
- [ ] Execute `git mv` (preserving history) for all items in Section 3.
- [ ] Verify no original files were deleted and `paper\`, `AIrevised\`, and `SPEC.md` remain accessible.
- [ ] Proceed to Stage 2 (`TASKCODE.md`).
