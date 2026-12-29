# TASKCODE.md — Stage 2: Code Revision & AD Regeneration Plan

This document outlines the Stage 2 code revisions, Python 3 / Meson-F2PY migration, and Tapenade 3.16 CLI regeneration workflow. Original sources and Tapenade 2.2.2 outputs remain preserved per `TASKFOLDER.md`.

## 1. Environment & Build Targets
- **Master Python**: `C:\PF\anaconda3\python.exe` (replace legacy `.venv` and Python 2 assumptions).
- **Build system**: Modern `numpy.f2py` + `meson` / `ninja` (replacing deprecated `distutils` `--fcompiler=gnu95 --compiler=mingw32` `.bat` scripts). See `BUILD_MIGRATION.md` for side-by-side old vs. new commands and Meson usage.
- **Automatic Differentiation**: `C:\Works\libs\tapenade_3.16` via command line (keep both `ad\tapenade_3.16_raw\` and `ad\tapenade_3.16_mod\` alongside `ad\tapenade_2.2.2_orig\`).

## 2. Confirmed Theory Decisions & Deferred Items
1. **Unsteady Bernoulli / `Cp` convention (`∂Φ/∂t` confirmed by UHUK-2008-078)**:
   - **Eq. (3) (p. 2) & Eq. (18) (p. 8)**: $\frac{p_\infty - p}{\rho} = \frac{(\nabla\Phi)^2}{2} + \frac{\partial\Phi}{\partial t}$ in the **fixed (inertial) frame**.
   - **Probe derivative**: Pass **`probd = 0`** (`dpoints = 0`) to `superpose_d` so `phid` equals $\left.\frac{\partial\Phi}{\partial t}\right|_{\mathbf{x}}$ rather than the moving-probe material derivative. Add a Stage 2 unit test checking `superpose_d(..., probd=0) == superpose_d(..., probd=v_probe) - dot(vel, v_probe)`.
   - **Force & `Cp` sign**: **Eq. (25) (p. 12)** integrates $F = -\rho \int \left(\frac{\partial\Phi}{\partial t} + \frac{1}{2}|\nabla\Phi|^2\right)\mathbf{n}\,dS$, giving the added-mass benchmark $F = -\rho\dot{U}\pi a^2 [1, 0]^T$ for an accelerating circle (60 equal panels, $0$–$1\text{ m/s}^2$ and radius $1$–$10$, Figs. 4–5). Verify the combined `Cp` and force-integration signs in `scripts\scr2*.py` so they match Eq. (25) and standard $C_p = (p - p_\infty)/(\tfrac{1}{2}\rho V_0^2)$.
   - **Paper validation benchmarks (`page_10.png`–`page_13.jpg`)**:
     - Steady NACA 0012: $C_l$ vs. $\alpha$ ($0^\circ$–$16^\circ$) and $C_p$ at $\alpha = 8^\circ$ vs. XFOIL (Figs. 2–3).
     - Added mass circle: Figs. 4–5, Eq. (25).
     - Oscillating NACA 0012 (AGARD-R 702 CT1, $M=0.6$): $\alpha(t) = 2.89^\circ + 2.41^\circ \sin(\omega t)$, plot legend $\kappa = \omega c / (2U_\infty) = 0.0808$ (note: Eq. 26 prints the inverted fraction $2U_\infty/(\omega c)$).
2. **Fortran module wrapping via F2PY**:
   - `panelmodule.f90` is archived in `snapshots\discarded\`. Converting a Fortran module cleanly via F2PY (modern `meson` + module `.pyf` signatures) will be discussed and prototyped during Stage 2.
3. **`scr2_doublet.py`**:
   - Currently byte-identical to `scr2.py` (uses source panels instead of doublet panels). Repair is deferred to Stage 2 once the active Python 3 + F2PY build works.

## 3. Code Bug-Fix Backlog (from `THEORY2CODE.md`)

| Priority | File / Routine | Issue | Planned Fix |
|---|---|---|---|
| High | `vortexpanel2d.f90` (`CONVORLOC`, `CONVORLOC_D`, `LINVORLOC`) | Uninitialized variable `zc` (confirmed by Tapenade `DF03` messages) | Initialize/define `zc` properly (or verify exact intended expression against `doubletpanel2d.f90` / theory) |
| High | `doubletpanel2d.f90` (`LINDOULOC`) | Uninitialized variable `zc` | Same check and initialization as `vortexpanel2d.f90` |
| High | `genass2d.f90:188-191` | `panelsigmad` never reset between loop iterations | Zero `panelsigmad` before populating each panel slice |
| High | `genass2d.f90:133` | `indphi = 0.0` regression / manual Tapenade patch | Re-audit after Tapenade 3.16 regeneration and fix properly |
| Medium | `sourcepanel2d.f90` | Hardcoded `w = sigma/2.0` at singular endpoints | Guard singular limits cleanly with tolerance rather than raw floating-point `== 0.0` |
| Medium | `panellib.py` | Undefined variables (`Omega0`/`Alpha0`, `body2D`, `dglocal==None`) | Fix references and replace `is None` / explicit defaults |
| Medium | `panelmodule.f90` | Broken `plotOnGrid` | Archived in `snapshots\discarded\`; revisit only if reviving module design |
| Low | `sourcepanel2d.f90`, `doubletpanel2d.f90`, `vortexpanel2d.f90` | `COMMON /constants/` for `pi` (produces `COMMON /constants_d/` in AD) | Replace with `PARAMETER (pi = ...)` or module constant in Stage 2 refactoring so Tapenade stops differentiating `pi` |
| Low | `genass2d.f90`, `superpose2d.f90` | Unused `dgloader` argument & `REAL*8` vs. `DOUBLE PRECISION` mismatch (`TC30`) | Clean up signatures after baseline parity tests pass |
| Low | `easymesh.py` | Fragile parsing / external `.exe` path assumptions | Point explicitly to `tools\easymesh_gcc2.exe` and harden I/O |
| Low | All `scripts\*.py` | Python 2 syntax (`print`, division, `xrange`, etc.) | Port to Python 3 (`C:\PF\anaconda3`) |

## 4. Tapenade 3.16 CLI Regeneration Commands

All original AD outputs were generated with **Tapenade 2.2.2 (r1822) - 05/04/2007** in forward (tangent) mode (`-d`). Below are the exact recovered differentiation heads and independent/dependent variables from the original `.f90` headers, translated into **Tapenade 3.16** CLI calls.

Set the executable path once in PowerShell (adjust if your Tapenade 3.16 batch wrapper is named `tapenade.bat`):

```powershell
$TAPENADE = "C:\Works\libs\tapenade_3.16\bin\tapenade.bat"
$SRC = ".\src"
$OUT = ".\ad\tapenade_3.16_raw"
```

### 4.1 `line2d.f90` — `linegeo` -> `linegeo_d`
Original header: `variations of output variables: tangent length normal point` w.r.t. `t v`.

```powershell
& $TAPENADE -d -head "linegeo(t v)/(tangent length normal point)" `
  -O "$OUT\AD_line2d" `
  "$SRC\line2d.f90"
```

### 4.2 `linegeo_d` -> `linegeo_d_d` (second tangent derivative)
Original header: `variations of output variables: pointd normald tangentd lengthd` w.r.t. `t v vd td`.

```powershell
& $TAPENADE -d -head "linegeo_d(t v vd td)/(pointd normald tangentd lengthd)" `
  -O "$OUT\AD_line2d_d" `
  "$OUT\AD_line2d\linegeo_d.f90"
```

### 4.3 `sourcepanel2d.f90` — `sourcepanel` -> `sourcepanel_d`
Original header: `variations of output variables: vel phi` w.r.t. `g p sigma`. (Includes `panelgeometryaux.f90` so `panelgeometry_d` is differentiated cleanly.)

```powershell
& $TAPENADE -d -head "sourcepanel(g p sigma)/(vel phi)" `
  -O "$OUT\AD_sourcepanel" `
  "$SRC\sourcepanel2d.f90" "$SRC\panelgeometryaux.f90"
```

### 4.4 `doubletpanel2d.f90` — `doubletpanel` -> `doubletpanel_d`
Original header: `variations of output variables: vel phi` w.r.t. `g p mu`.

```powershell
& $TAPENADE -d -head "doubletpanel(g p mu)/(vel phi)" `
  -O "$OUT\AD_doubletpanel" `
  "$SRC\doubletpanel2d.f90" "$SRC\panelgeometryaux.f90"
```

### 4.5 `vortexpanel2d.f90` — `vortexpanel` -> `vortexpanel_d`
Original header: `variations of output variables: vel phi` w.r.t. `g p gamma`.

```powershell
& $TAPENADE -d -head "vortexpanel(g p gamma)/(vel phi)" `
  -O "$OUT\AD_vortexpanel" `
  "$SRC\vortexpanel2d.f90" "$SRC\panelgeometryaux.f90"
```

### 4.6 `genass2d.f90` — `assgen` -> `assgen_d`
Original header: `variations of output variables: a b` w.r.t. `sigma nodes dnodes`.
Note from `genass2d_d.msg`: Tapenade emits `(AD09)` warnings asking for differentials of callback arguments `fgeometry` and `finfluence`. Copy the generated output to `ad\tapenade_3.16_mod\AD_assgen2d\` before re-applying any required callback-signature patches (and document every manual line diff against `ad\tapenade_3.16_raw\`).

```powershell
& $TAPENADE -d -head "assgen(sigma nodes dnodes)/(a b)" `
  -O "$OUT\AD_assgen2d" `
  "$SRC\genass2d.f90"
```

### 4.7 `superpose2d.f90` — `superpose` -> `superpose_d`
Original header: `variations of output variables: vel phi` w.r.t. `sigma nodes prob`.
Note from `superpose2d_d.msg`: Tapenade emits `(AD09)` asking for the differential of callback `finfluence`. Adapt in `ad\tapenade_3.16_mod\AD_superpose2d\` after inspecting the raw output.

```powershell
& $TAPENADE -d -head "superpose(sigma nodes prob)/(vel phi)" `
  -O "$OUT\AD_superpose2d" `
  "$SRC\superpose2d.f90"
```

### 4.8 Optional Diff Step (2.2.2 vs. 3.16)
Before replacing any routine used by the solver, compare the original Tapenade 2.2.2 file with the regenerated 3.16 output:

```powershell
git diff --no-index ".\ad\tapenade_2.2.2_orig\AD_sourcepanel\sourcepanel_d.f90" `
                    ".\ad\tapenade_3.16_raw\AD_sourcepanel\sourcepanel_d.f90"
```

> **Note**: Exact `tapenade.bat` flag syntax (e.g., `-O` vs. `-o`, `-head` quoting on Windows PowerShell) should be smoke-tested on `line2d.f90` first with your local `C:\Works\libs\tapenade_3.16` installation.

## 5. Stage 2 Execution Order
1. Verify `C:\PF\anaconda3\python.exe`, `numpy`, `meson`, `ninja`, and a working Fortran compiler (`gfortran` / MinGW-w64) per `BUILD_MIGRATION.md`.
2. Build **unmodified** Fortran sources via Meson/F2PY to establish a baseline against `snapshots\runs\set0\`.
3. Port Python scripts (`scripts\*.py`) to Python 3 and run a regression check against `snapshots\runs\set0\forcemoment.dat`.
4. Fix High-priority bugs (`zc`, `panelsigmad`, `indphi`), rebuild, and re-verify.
5. Regenerate AD files with Tapenade 3.16 into `ad\tapenade_3.16_raw\`, patch callbacks in `ad\tapenade_3.16_mod\`, and diff against `ad\tapenade_2.2.2_orig\`.
6. Resolve the $D\phi/Dt$ vs. $\partial\phi/\partial t$ Bernoulli question once you finish reviewing the paper.
7. Fix `scr2_doublet.py` and prototype modern Fortran-module wrapping via F2PY.
