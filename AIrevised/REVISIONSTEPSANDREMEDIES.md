# REVISIONSTEPSANDREMEDIES.md — Summary of Revision Steps, Issues & Remedies

This document logs the concrete steps completed during Stage 1 (folder restructuring) and Stage 2 (environment migration, baseline parity, Fortran bug fixes, validation, and Tapenade 3.16 CLI regeneration) for `genpanellib_revise`, along with every issue encountered and its remedy.

## 1. Stage 1 — Folder Restructuring (`TASKFOLDER.md`)

| Step | Action Taken | Issue / Detail | Remedy / Outcome |
|---|---|---|---|
| Clean layout | Created `src\`, `src\f2py_sig\`, `scripts\`, `tools\`, `build\legacy_bat\`, `ad\tapenade_2.2.2_orig\`, `ad\tapenade_3.16_raw\`, `ad\tapenade_3.16_mod\`, `runs\`, `snapshots\`. | Mix of tracked and untracked files (`*.o`, `*.pyc`). | Used `git mv` for tracked items (preserving history) and `Move-Item` for untracked binaries. Zero files deleted. |
| Archive unused & legacy items | Moved `*~` backups, `run1`–`run4`, `forcemoment.dat`, legacy `*.pyd`/`*.o`/`*.pyc`/`tmp\`, EasyMesh scratch files, and `panelmodule.f90` into `snapshots\`. | Standardized snapshot folder naming. | Used plural `snapshots\` consistently (`backups\set0\`, `runs\set0\`, `compiled\set0\`, `compiled\set1_originalcode\`, `easymesh_scratch\set0\`, `discarded\`). |
| Baseline Python 3.13 binaries | After first Python 3.13 / Meson build succeeded, saved a copy of all 6 unmodified-source `.cp313-win_amd64.pyd` files. | Avoid recompiling later if comparing against unmodified Fortran sources. | Copied into `snapshots\compiled\set1_originalcode\`. |

## 2. Theory Confirmation — `UHUK-2008-078` (`page_0.png`–`page_13.jpg`)

| Item | Finding | Impact on Code |
|---|---|---|
| Local PNG reading | Direct file-tool reads on local PNGs dumped raw binary text. | Uploaded pages directly into chat (`page_0`–`page_13`) so equations could be verified visually. |
| Unsteady Bernoulli (Eqs. 3, 18, 25) | Fixed (inertial) frame uses Eulerian $\frac{\partial\Phi}{\partial t}$: $\frac{p_\infty - p}{\rho} = \frac{1}{2}|\nabla\Phi|^2 + \frac{\partial\Phi}{\partial t}$, and force integral $F = -\rho\int\left(\frac{\partial\Phi}{\partial t} + \frac{1}{2}|\nabla\Phi|^2\right)\mathbf{n}\,dS$. | Confirmed `probd = 0` (`0*dprob`) is required in `superpose2d.superpose_d`. Checked that `scr2.py` and `scr2_1.py` already pass `0*dprob`. |
| Paper validation cases | Steady NACA 0012 (Figs. 2–3), added-mass accelerating circle (Eqs. 24–25, Figs. 4–5), oscillating NACA 0012 AGARD-R 702 CT1 (Eq. 26, Fig. 6). | Noted minor paper typo in Eq. 26 ($\kappa = 2U_\infty/(\omega c)$ vs. standard plot legend $\kappa = \omega c/(2U_\infty) = 0.0808$). |

## 3. Environment & Build Migration (`BUILD_MIGRATION.md`)

| Issue Encountered | Root Cause | Remedy |
|---|---|---|
| Legacy `.bat` scripts fail on Python 3.13 / NumPy 2.6.0 | `numpy.distutils` (`--fcompiler=gnu95 --compiler=mingw32`) was removed in NumPy 2 / Python 3.12+. | Replaced with `numpy.f2py -c --backend meson` + Ninja (`build\build_all.bat` for `cmd.exe` and `build\build_all.ps1` for PowerShell). |
| Old `.venv` pointed to MSYS64 Python | Mixed environment. | Renamed old env to `.venv_old\` and created a fresh `.venv` from `C:\PF\anaconda3` (Python 3.13.0) with `numpy` (2.6.0), `meson` (1.13.1), `ninja`, and `matplotlib`. |
| `mingw32-make` instead of `make` | Not an error. | Meson uses **Ninja** (`.venv\Scripts\ninja.exe`), not `make` / `mingw32-make`. |
| `cc1.exe - Entry Point Not Found: clock_gettime64` | Anaconda's `(base)` `Library\bin\libwinpthread-1.dll` shadowed MSYS64's newer DLL on `PATH` for GCC 15.2.0. | Prepended `set "PATH=C:\PF\msys64\mingw64\bin;%PATH%"` at the top of `build\build_all.bat`. |
| Console flooded by `Warning: Nonconforming tab character [-Wtabs]` | Legacy Fortran 90 indentation uses literal tabs. | Suppressed during baseline/bug-fix builds with `set "FFLAGS=-Wno-tabs"` so real warnings stand out (can replace tabs with spaces later). |
| Runtime DLL dependency (`libgfortran-5.dll`, etc.) | Default MinGW builds dynamically link runtime DLLs. | Added `os.add_dll_directory(r"C:\PF\msys64\mingw64\bin")` to Python drivers. Static runtime linking will be evaluated in the standalone `build\meson.build` step. |
| PowerShell vs. `cmd.exe` mismatch | User runs standard Command Prompt (`cmd.exe`). | Provided `build\build_all.bat` and `build\run_tapenade_3_16.bat` in native `cmd.exe` syntax. |

## 4. Python 3 & NumPy 2 Port (`scripts\*.py`)

| Issue Encountered | Remedy |
|---|---|
| Python 2 syntax (`print`, `file()`, `string.split`, `map()` returning lists, `/` integer division) | Updated all 7 scripts (`panellib.py`, `easymesh.py`, `plotforcemoment.py`, `scr1.py`, `scr2.py`, `scr2_1.py`, `scr2_doublet.py`) to Python 3 syntax (`print(...)`, `with open(...)`, `str.split()`, list comprehensions, `//`). |
| NumPy 2 removals & deprecations (`numpy.int`, `import pylab`, `== None`) | Replaced with `int`, `import matplotlib.pyplot as pylab`, raw strings (`r'$\sigma$'`, `r'$d\sigma/dt$'`), and `is None` in `panellib.py`. |
| Relocated `easymesh_gcc2.exe` | Pointed `scripts\easymesh.py` explicitly to `..\tools\easymesh_gcc2.exe`. |
| Output clutter in repo root & Matplotlib open-figure accumulation | Run drivers from inside `runs\<case>\` using `pushd` / `popd`; moved previous `scr2.py` outputs to `runs\scr2_baseline\`; added `pylab.close('all')` in `scr2_1.py`. |
| Baseline parity check | Ran `scr2_1.py` (30 steps) and compared with `fc /L snapshots\runs\set0\forcemoment.dat runs\scr2_1_baseline\forcemoment.dat` → **`FC: no differences encountered`**. |

## 5. High-Priority Fortran Bug Fixes

| File & Routine | Bug / Root Cause | Remedy |
|---|---|---|
| `src\genass2d.f90` (`ASSGEN_D`) | `panelsigmad` was never reset inside `DO l=1,nsigmaperloader` (risking stale derivatives for multi-DOF panels). | Added `panelsigmad = 0.0` right below `panelsigma = 0.0`. |
| `src\doubletpanel2d.f90` (`LINDOULOC`) | Uninitialized variable `zc` (typo for `z`). | Replaced `zc` with `z` and removed unused `zc` declaration. |
| `src\vortexpanel2d.f90` (`CONVORLOC`, `LINVORLOC`, `CONVORLOC_D`) | Uninitialized variable `zc` (typo for `z`); `CONVORLOC_D` missed `z`/`zd` tangent derivative terms. | Replaced `zc` with `z` and restored exact `zd` terms in `theta1d`, `theta2d`, `r1sqrd`, `r2sqrd` (matching `CONDOULOC_D`). |
| Rebuild & parity verification | Logged in `build\f2pyBuildMessageAfterFirstBugResolveAttempt.txt`. | Zero Fortran errors/warnings; all 6 `.pyd` extensions imported OK; `scr2_1.py` again returned **`FC: no differences encountered`**. |

## 6. Verification Tests

### 6.1 Added-Mass Accelerating Circle (`scripts\test_added_mass.py`, UHUK-2008-078 Eq. 25)
- **Log**: `scripts\addedMassTestDump.txt`
- **Eulerian vs. material derivative (`probd = 0`)**:
  `max |phid(probd=v) - (phid(probd=0) + vel·v)| = 3.775e-15` (exact to machine precision).
- **Normal & `Cp` sign finding**:
  - For a CCW circle, `NVAL` from `line2d.linegeo_d_d` points **inward** (`mean((P - pref) · NVAL / R) = -0.998630`).
  - `scr2*.py` computes `(p_inf - p) / (0.5 * rho * V0^2) = -Cp` and multiplies by inward `NVAL = -n_out`, which cancels the two minus signs and yields **`-F_on_body`** (`Fx_scr2 = +3.20971` vs. physical reaction force `Fx_out = -3.20971` at `A0 = 1.0`, `R = 1.0`).
- **Agreement with theory** ($F_x = -\rho \dot{U} \pi R^2$, 60 equal panels):
  - Acceleration sweep (`R = 1.0`, `A0 = 0.0`–`1.0`): **2.168%** error (flat-panel discretization).
  - Radius sweep (`A0 = 1.0`, `R = 1.0`–`10.0`): **2.168%–2.177%** error ($R^2$ scaling confirmed).

### 6.2 Doublet Repair & Vortex/Doublet Finite-Difference Check (`scripts\scr2_doublet.py`, `scripts\test_vortex_doublet.py`)
- Updated `scripts\scr2_doublet.py` from `sourcepanel2d.sourcepanel_d` to `doubletpanel2d.doubletpanel_d`.
  - Steady circle at $t=0$: uniform diagonal `9.12075864` across all 90 panels; `FX = 1.21e-14`, `FY = 2.29e-15`, `MOM = -1.12e-16`.
- Central FD check ($\varepsilon = 10^{-7}$, `scripts\vortexDoubletFDtestOutput.txt`):
  - `sourcepanel_d`: `|veld - FD| = 8.467e-10`, `|phid - FD| = 2.875e-10`
  - `doubletpanel_d`: `|veld - FD| = 1.128e-09`, `|phid - FD| = 6.965e-11`
  - `vortexpanel_d`: `|veld - FD| = 8.467e-10`, `|phid - FD| = 1.355e-09` (exact 90° rotation of `sourcepanel_d` velocity).
  - `lindouloc` and `linvorloc` return clean finite values.

## 7. Tapenade 3.16 CLI Regeneration (`build\run_tapenade_3_16.bat`)

| Issue Encountered | Root Cause | Remedy |
|---|---|---|
| `"File not found" / "No input files"` | Windows backslash relative paths inside Tapenade's Java CLI wrapper. | Switched arguments to forward slashes (`src/line2d.f90`, `ad/tapenade_3.16_raw/...`). |
| `(AD06) no active input nor output` | Reversed `-head` syntax. Tapenade expects **`"proc(dependent_outputs)/(independent_inputs)"`**. | Fixed all 7 `-head` strings (e.g., `"linegeo(tangent length normal point)/(t v)"`). |
| Output file naming (`line2d_d.f90` vs. `linegeo_d.f90`) | Tapenade 3.16 CLI names output after the input file rather than the routine name. | Added `if exist` check for `line2d_d.f90` in step 2. |
| Result (`build\tapenade_3_16_log.txt`) | All 7 AD outputs generated under `ad\tapenade_3.16_raw\`. | **Zero `DF03` uninitialized-variable warnings** and **zero `TC30` type mismatches**. Original Tapenade 2.2.2 outputs remain untouched in `ad\tapenade_2.2.2_orig\`. *(Note: step 2 differentiated `linegeo_d0` because `src\line2d.f90` already defines `linegeo_d`.)* |

## 8. Completed Follow-Up Items

### 8.1 Tapenade 2.2.2 vs. 3.16 Diff
- Confirmed Tapenade 3.16 automatically inserts `panelsigmad = 0.0_8` in `assgen_d` (matching our manual fix) and fixes `indphi`/`indphid` to scalars (vs. 2.2.2's buggy rank-1 arrays).
- Zero `DF03` uninitialized-variable warnings and zero `TC30` type mismatches in `build\tapenade_3_16_log.txt`.

### 8.2 Single `build\meson.build` (Dynamic & Static Runtime Linking)
- Added `build\meson.build`, `build\meson_options.txt` (`static_runtime` boolean, default `false`), and `build\meson_build.bat` (builds `build\builddir_dyn\` and `build\builddir_static\`).
- Both dynamic and static builds completed **51/51 Ninja targets** and passed `All 6 Meson extensions imported OK`. User copied static `.pyd` binaries to `snapshots\compiled\set3_mesonsingle_static\`.

### 8.3 F2PY Fortran 90 Module Study
- Documented modern F2PY + Meson module wrapping (`-f2pywrappers2.f90`, `parameter` instead of `COMMON`, `SELECT CASE (panel_kind)` instead of callbacks) in `AIrevised\F2PY_MODULES_GUIDE.md`.

### 8.4 Steady NACA 0012 Validation (`scripts\test_naca0012.py`, UHUK-2008-078 Figs. 2–3)
- **Initial run (`scripts\NACA0012Output.txt`)**: pure constant-strength vortex panel with exterior Neumann BC gave accurate `Cl_KJ` (`0.9662` at $8^\circ$, `1.9136` at $16^\circ$) but suffered from the classic odd–even checkerboard mode (`Cp_min = -27.76` at $0^\circ$, `-49.84` at $8^\circ$, `Cl_press = 1.0808`).
- **Remedy & revised run (`scripts\NACA0012Output_afterRevision1.txt`)**: switched `scripts\test_naca0012.py` to the well-conditioned **Hess–Smith** formulation (`sourcepanel2d.sourcepanel` constant sources + one global `vortexpanel2d.vortexpanel` circulation $\gamma$, Kutta condition $v_{t,0} + v_{t,N-1} = 0$, $N = 80$):
  - `cond(A) = 8.59e+01`, Kutta residual $\le 8.88 \times 10^{-16}$.
  - $\alpha = 0^\circ$: `Cl_press = 0.0000`, `Cl_KJ = 0.0000`, `Cp_min = -0.4113`.
  - $\alpha = 8^\circ$: `Cl_press = 0.9611`, `Cl_KJ = 0.9696` (target $0.96\text{–}0.97$), `Cp_min = -4.2163` (target $\approx -4.5$).
  - $\alpha = 16^\circ$: `Cl_press = 1.9033`, `Cl_KJ = 1.9203` (target $1.91$).
  - `Cl_press` and `Cl_KJ` agree within **0.88%** across $\alpha = 0^\circ\text{–}16^\circ$. Plots saved in `runs\naca0012_validation\`.

### 8.5 Oscillating NACA 0012 Validation (`scripts\test_naca0012_osc.py`, `testNACA0012_osc.bat`, AGARD-R 702 CT1)
- **Log**: `scripts\OscillatingNACA0012Outputs.txt` ($\alpha(t) = 2.89^\circ + 2.41^\circ\sin(\omega t)$, $\kappa = \omega c/(2U_\infty) = 0.0808$, $N = 60$, 3 periods, 60 steps/period, $\Delta t = 0.6480$).
- **Results (period 3)**:
  - `alpha` $\in [0.48^\circ, 5.30^\circ]$, `Cl_KJ` $\in [0.0991, 0.6004]$ (centered near steady $C_l(2.89^\circ) \approx 0.349$).
  - Mean $\alpha = 2.89^\circ$: ascending `0.3068`, descending `0.3925` (counter-clockwise hysteresis loop width **`+0.0856`**).
- Plots saved in `runs\naca0012_osc\` (`naca0012_osc_cl.png`, `naca0012_osc_history.png`).
