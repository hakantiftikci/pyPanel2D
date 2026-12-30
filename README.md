# Unsteady Panel Solver in Python+Fortran+Tapenade 

A modernized 2D unsteady panel-method solver written in **Fortran 90**, differentiated with **Tapenade** (forward/tangent-mode automatic differentiation), compiled into Python C-extensions via **F2PY + Meson**, and driven from **Python 3.13 / NumPy 2**.

> **AI-Assistance Notice:** The 2026 repository restructuring, Python 3 / NumPy 2 / Meson migration, Fortran bug fixes, Tapenade 3.16 CLI regeneration, validation scripts, documentation, and this README were developed collaboratively with **Gemini (AI assistant)**. Every code edit, build command, AD regeneration, and validation benchmark was executed and verified locally by the repository author on Windows (`cmd.exe`, Anaconda Python 3.13.0, GCC/gfortran 15.2.0, Tapenade 3.16). See [Detailed AI Assistance](#detailed-ai-assistance) below for the full breakdown.

## Overview & History

`Unsteady Panel` is a revised edition of the original 2007–2008 2D unsteady panel library developed for the [**UHUK-2008-078**](https://www.researchgate.net/publication/293251252_OTOMATIK_TUREV_ARACLARI_ve_DURAGAN_OLMAYAN_PANEL_KOD_COZUMLERINE_UYGULAMASI) (also in [UHUK page](https://uhuk.org.tr/bildiri.php/UHUK-2008-078)) conference paper (*Automatic Differentiation for Unsteady Panel Methods*). The original codebase used:

- Fortran 90 geometry, panel-influence (`source`, `doublet`, `vortex`), matrix-assembly, and superposition kernels.
- **Tapenade 2.2.2 (r1822, May 2007)** to generate exact tangent-mode derivatives (`*_d` and `*_d_d`) for moving bodies, surface velocities, and Eulerian potential time derivatives $`\partial \Phi / \partial t`$.
- Legacy `numpy.distutils` MinGW `.bat` scripts and Python 2 driver scripts.

This revision restructures the repository cleanly, migrates the build to **F2PY + Meson/Ninja** (supporting both dynamic and static MinGW runtime linking), ports all drivers to Python 3 / NumPy 2, fixes high-priority Fortran and AD bugs, regenerates AD code with **Tapenade 3.16**, and validates the solver against the benchmarks in **UHUK-2008-078**.

## Repository Layout

```text
genpanellib_revise/
├── src/                    # Active Fortran 90 kernels + f2py_sig/
├── scripts/                # Python 3 drivers, validation scripts & saved logs
├── tools/                  # easymesh_gcc2.exe (2D unstructured mesher)
├── build/                  # meson.build, meson_build.bat, build_all.bat, run_tapenade_3_16.bat
│   ├── legacy_bat/         # Archived distutils .bat scripts
│   ├── builddir_dyn/       # Dynamic-runtime Meson build output
│   └── builddir_static/    # Static-runtime Meson build output
├── ad/
│   ├── tapenade_2.2.2_orig/ # Original 2007 Tapenade 2.2.2 outputs
│   ├── tapenade_3.16_raw/   # Unmodified Tapenade 3.16 CLI outputs
│   └── tapenade_3.16_mod/   # Patched AD outputs (callback adaptations)
├── runs/                   # Isolated runtime outputs (via pushd/popd)
├── snapshots/              # Preserved backups, baseline runs, compiled .pyd sets, discarded files
└── AIrevised/              # Revision notes, build migration & F2PY module guides
```

## Basic Theory of 2D Panel Methods

### Governing Equation & Singularity Elements

For incompressible, inviscid, irrotational flow around a moving 2D body, the velocity potential $`\Phi(\mathbf{x}, t)`$ satisfies Laplace's equation:

```math
\nabla^2 \Phi = 0, \qquad \mathbf{V} = \nabla \Phi
```

The body boundary (and optional wake) is discretized into $`N`$ straight line panels. By Green's identity, the disturbance potential is represented by superposing elementary solutions along each panel $`[x_1, x_2]`$ in its local frame $`(x, z)`$:

| Singularity | Strength | Local Velocity $`(u, w)`$ | Physical Role |
|---|---|---|---|
| **Constant Source** (`sourcepanel2d`) | $`\sigma`$ | $`u = \frac{\sigma}{4\pi}\ln\frac{r_1^2}{r_2^2},\quad w = \frac{\sigma}{2\pi}(\theta_2 - \theta_1)`$ | Thickness / normal-velocity jump |
| **Constant Doublet** (`doubletpanel2d`) | $`\mu`$ | Normal-dipole potential jump $`\Delta\Phi = \mu`$ | Potential jump / wake sheets |
| **Constant Vortex** (`vortexpanel2d`) | $`\gamma`$ | $`u = \frac{\gamma}{2\pi}(\theta_2 - \theta_1),\quad w = \frac{\gamma}{4\pi}\ln\frac{r_2^2}{r_1^2}`$ | Circulation & lift generation |

Here $`r_1^2 = (x - x_1)^2 + z^2`$, $`r_2^2 = (x - x_2)^2 + z^2`$, $`\theta_1 = \mathrm{atan2}(z, x - x_1)`$, and $`\theta_2 = \mathrm{atan2}(z, x - x_2)`$.

All three Fortran panel kernels share a uniform 7-argument interface:

```fortran
SUBROUTINE <KERNEL>(G, nG, S, nS, P, VEL, PHI)
```

where `S` is `SIGMA`, `MU`, or `GAMMA`.

### Boundary Conditions & Unsteady Formulation

Enforcing no-penetration on each panel collocation point yields the linear system $`A \sigma = b`$, where $`A`$ holds normal-velocity influence coefficients and $`b`$ encodes the freestream and moving-body surface velocity.

In the **fixed (inertial) frame**, the unsteady Bernoulli equation (**UHUK-2008-078**, Eqs. 3 & 18) relates surface pressure directly to the Eulerian time derivative $`\partial\Phi / \partial t`$:

```math
\frac{p_\infty - p}{\rho} = \frac{1}{2}|\nabla\Phi|^2 + \frac{\partial\Phi}{\partial t}
```

Differentiating the linear system $`A\sigma = b`$ with respect to time gives the exact sensitivity equation for the time rate of change of singularity strengths (**Eq. 19**):

```math
\frac{d\sigma}{dt} = A^{-1}\left(\frac{db}{dt} - \frac{dA}{dt}\,\sigma\right)
```

In the code, passing **`probd = 0`** to `superpose_d` evaluates the **Eulerian** derivative $`\left.\partial\Phi/\partial t\right|_{\mathbf{x}}`$ rather than the moving-probe material derivative $`D\Phi/Dt = \partial\Phi/\partial t + \mathbf{V}\cdot\mathbf{v}_{\text{probe}}`$ .

Pressure integration yields hydrodynamic force (**Eq. 25**):

```math
\mathbf{F} = -\rho \int_S \left(\frac{\partial\Phi}{\partial t} + \frac{1}{2}|\nabla\Phi|^2\right)\mathbf{n}\,dS
```

For an accelerating cylinder of radius $`R`$ and acceleration $`\dot{U}`$ in quiescent fluid, this recovers the classical added-mass force $`F_x = -\rho \dot{U} \pi R^2`$. For an oscillating lifting airfoil (AGARD-R 702 CT1), Kelvin's circulation theorem ($`\Gamma_{\text{body}}(t) - \Gamma_{\text{body}}(t-\Delta t) + \Gamma_{\text{wake,new}} = 0`$) couples wake vortex shedding to the trailing-edge Kutta condition.

## Automatic Differentiation & Tapenade (SCT)

Rather than approximating time derivatives with finite differences (which suffer from step-size tuning and truncation/cancellation error) or runtime operator overloading, this project uses **Tapenade** in **forward (tangent) mode** via **Source Code Transformation (SCT)**.

SCT parses the primal Fortran 90 AST, applies the chain rule statement-by-statement at compile-generation time, and emits plain, fast, static Fortran 90 source files (`*_d.f90`). Every active variable $`x`$ receives a companion tangent variable $`x_d = \dot{x}`$, while passive integer dimensions remain unchanged. Second derivatives (needed for accelerating/deforming boundary normals in `line2d.f90`) are produced by running Tapenade a second time on `LINEGEO_D` to obtain `LINEGEO_D_D`.

### Project Example: `CONVORLOC` → `CONVORLOC_D`

For a constant-strength vortex panel with local coordinates $`(x, z)`$, length $`x_2`$ (with $`x_1 = 0`$), and strength $`\gamma`$, the primal expressions are:

```math
\text{fac} = \frac{\gamma}{2\pi}, \qquad \theta_i = \mathrm{atan2}(z,\, x - x_i), \qquad r_i^2 = (x - x_i)^2 + z^2
```

```math
u = \text{fac}\,(\theta_2 - \theta_1), \qquad w = \frac{\text{fac}}{2}\ln\frac{r_2^2}{r_1^2}, \qquad \phi = -\text{fac}\left[(x - x_1)\theta_1 - (x - x_2)\theta_2 + \frac{z}{2}\ln\frac{r_1^2}{r_2^2}\right]
```

Differentiating in forward mode gives:

```math
\dot{\theta}_i = \frac{\dot{z}(x - x_i) - (\dot{x} - \dot{x}_i)z}{z^2 + (x - x_i)^2}, \qquad \dot{(r_i^2)} = 2(x - x_i)(\dot{x} - \dot{x}_i) + 2z\dot{z}
```

```math
\dot{u} = \dot{\text{fac}}\,(\theta_2 - \theta_1) + \text{fac}\,(\dot{\theta}_2 - \dot{\theta}_1), \qquad \dot{w} = \frac{1}{2}\left[\dot{\text{fac}}\ln\frac{r_2^2}{r_1^2} + \text{fac}\,\frac{\dot{(r_2^2)}\,r_1^2 - r_2^2\,\dot{(r_1^2)}}{r_1^2\,r_2^2}\right]
```

**Primal Fortran (`src/vortexpanel2d.f90`, lines 27–45):**

```fortran
fac = gamma/(2*pi)

theta1 = atan2(z,x-x1)
theta2 = atan2(z,x-x2)

r1sqr = (x-x1)**2+z**2
r2sqr = (x-x2)**2+z**2

u = +fac*(theta2-theta1)
w = +fac*(log(r2sqr/r1sqr))/2.0
phi = -fac*((x-x1)*theta1-(x-x2)*theta2+(z/2.0)*log(r1sqr/r2sqr))
```

**Differentiated Fortran (`CONVORLOC_D`, lines 191–219):**

```fortran
facd = gammad/(2*pi)
fac = gamma/(2*pi)
theta1d = (zd*(x-x1)-xd*z)/(z**2+(x-x1)**2)
theta1 = ATAN2(z, x - x1)
theta2d = (zd*(x-x2)-(xd-x2d)*z)/(z**2+(x-x2)**2)
theta2 = ATAN2(z, x - x2)
r1sqrd = 2*(x-x1)*xd + 2*z*zd
r1sqr = (x-x1)**2 + z**2
r2sqrd = 2*(x-x2)*(xd-x2d) + 2*z*zd
r2sqr = (x-x2)**2 + z**2
...
ud = facd*(theta2-theta1) + fac*(theta2d-theta1d)
u = fac*(theta2-theta1)
wd = (facd*LOG(r2sqr/r1sqr)+fac*(r2sqrd*r1sqr-r2sqr*r1sqrd)/(r1sqr*&
&  r2sqr))/2.0
w = fac*LOG(r2sqr/r1sqr)/2.0
phid = -(facd*((x-x1)*theta1-(x-x2)*theta2+z/2.0*LOG(r1sqr/r2sqr))+&
&  fac*(xd*theta1+(x-x1)*theta1d-(xd-x2d)*theta2-(x-x2)*theta2d+zd*&
&  LOG(r1sqr/r2sqr)/2.0+z*(r1sqrd*r2sqr-r1sqr*r2sqrd)/(2.0*r2sqr*&
&  r1sqr)))
phi = -(fac*((x-x1)*theta1-(x-x2)*theta2+z/2.0*LOG(r1sqr/r2sqr)))
```

> **Note:** During this revision, missing `z`/`zd` tangent derivative terms were restored in `CONVORLOC_D` (verified against central finite differences to $`\sim 10^{-10}`$).

## Revisions Performed

### 1. Folder Revision Steps (Stage 1)

```mermaid
flowchart TD
    A["Audit legacy root directory<br/>(flat mix of .f90, .py, .bat, .pyd, .o, runs)"] --> B["Create target layout:<br/>src\, src\f2py_sig\, scripts\, tools\,<br/>build\legacy_bat\, ad\, runs\, snapshots\"]
    B --> C["Move tracked files via git mv<br/>(preserve git history, zero deletions)"]
    B --> D["Move untracked artifacts via Move-Item<br/>(*.o, *.pyc, legacy *.pyd)"]
    C --> E["Sort active sources:<br/>Fortran -> src\<br/>Python drivers -> scripts\<br/>easymesh_gcc2.exe -> tools\<br/>old .bat -> build\legacy_bat\"]
    C --> F["Archive original Tapenade 2.2.2<br/>AD_* -> ad\tapenade_2.2.2_orig\"]
    D --> G["Archive baselines & discarded items:<br/>snapshots\backups\set0\<br/>snapshots\runs\set0\<br/>snapshots\compiled\set0\<br/>snapshots\easymesh_scratch\set0\<br/>snapshots\discarded\panelmodule.f90"]
    E --> H["Prepare empty AD targets:<br/>ad\tapenade_3.16_raw\<br/>ad\tapenade_3.16_mod\"]
    H --> I["Save first Meson/Py3.13 baseline .pyd<br/>-> snapshots\compiled\set1_originalcode\"]
```

### 2. Code Revision Steps (Stage 2)

```mermaid
flowchart TD
    A["Verify theory from UHUK-2008-078<br/>(Eqs. 3, 18, 19, 24-26)"] --> B["Migrate toolchain:<br/>Anaconda Python 3.13 .venv + NumPy 2.6.0<br/>Meson 1.13.1 + Ninja 1.13.2 + GCC/gfortran 15.2.0"]
    B --> C["Add build\build_all.bat & prepend<br/>C:\PF\msys64\mingw64\bin to PATH<br/>(fixes libwinpthread-1.dll clash)"]
    C --> D["Port 7 Python scripts to Py3 / NumPy 2<br/>+ os.add_dll_directory + ..\tools\easymesh_gcc2.exe"]
    D --> E["Baseline parity check:<br/>scr2_1.py vs snapshots\runs\set0\forcemoment.dat<br/>(FC: no differences encountered)"]
    E --> F["Fix High-priority Fortran bugs:<br/>genass2d.f90 (panelsigmad = 0.0)<br/>doubletpanel2d.f90 (zc -> z)<br/>vortexpanel2d.f90 (zc -> z & zd terms)"]
    F --> G["Rebuild (zero warnings/errors) & re-verify:<br/>scr2_1.py parity + test_added_mass.py (2.17%)<br/>+ scr2_doublet.py + FD test (~1e-9 to 1e-11)"]
    G --> H["Regenerate AD via Tapenade 3.16 CLI<br/>(build\run_tapenade_3_16.bat)<br/>& diff 2.2.2 vs 3.16 (0 DF03/TC30 warnings)"]
    H --> I["Create single build\meson.build<br/>+ static_runtime option<br/>(51/51 Ninja targets, dynamic & static)"]
    I --> J["Document F2PY F90 module study<br/>(AIrevised\F2PY_MODULES_GUIDE.md)"]
    J --> K["Steady NACA 0012 validation:<br/>pure vortex sawtooth -> Hess-Smith fix<br/>(cond=85.9, Cl=0.9611/0.9696, Cp_min=-4.22 at 8 deg)"]
    K --> L["Oscillating NACA 0012 validation:<br/>AGARD-R 702 CT1, kappa=0.0808<br/>(Cl=[0.0991, 0.6004], loop width=+0.0856)"]
    L --> M["Update TASKCODE.md &<br/>REVISIONSTEPSANDREMEDIES.md"]
```

### 3. Coding & Development Workflow (Temporal Order & Common Signatures)

```mermaid
flowchart TD
    subgraph S1["Phase 1: Primal Fortran & Common Signatures (src\)"]
        P1["Geometry kernel (line2d.f90):<br/>LINEGEO(V, nV, t, length, point, tangent, normal)"]
        P2["Panel influence kernels (uniform pattern):<br/>SOURCEPANEL(G, nG, SIGMA, nSIGMA, P, VEL, PHI)<br/>DOUBLETPANEL(G, nG, MU, nMU, P, VEL, PHI)<br/>VORTEXPANEL(G, nG, GAMMA, nGAMMA, P, VEL, PHI)"]
        P3["Assembly kernel (genass2d.f90):<br/>ASSGEN(NODES, dNODES, ..., fGEOMETRY, fINFLUENCE,<br/>PERTURBTAN, PERTURBNOR, A, B)"]
        P4["Field evaluation kernel (superpose2d.f90):<br/>SUPERPOSE(fINFLUENCE, NODES, ..., PROB, nPROB,<br/>VEL, PHI, nNODEPERPANEL)"]
        P1 --> P2 --> P3 --> P4
    end

    subgraph S2["Phase 2: Automatic Differentiation (Tapenade CLI)"]
        T1["Run forward-mode AD (-d):<br/>tapenade.bat -d -head &quot;proc(outputs)/(inputs)&quot;<br/>-O ad/tapenade_3.16_raw/AD_&lt;name&gt; src/&lt;file&gt;.f90"]
        T2["Tangent signature pattern (*_d):<br/>every active arg X gets companion Xd<br/>e.g. PANEL(g, gd, ng, s, sd, ns, p, pd,<br/>vel, veld, phi, phid)"]
        T3["2nd derivative for geometry (*_d_d):<br/>LINEGEO_D -> LINEGEO_D_D(t, td, v, vd, ...)<br/>(needed for acceleration / curvature terms)"]
        T4["Audit & patch callback AD files<br/>in ad\tapenade_3.16_mod\ if needed<br/>(fGEOMETRY / fINFLUENCE external args)"]
        T1 --> T2 --> T3 --> T4
    end

    subgraph S3["Phase 3: F2PY Interface & Meson Build"]
        B1["Generate/maintain .pyf signature files<br/>(optional for modules: -f2pywrappers2.f90)"]
        B2["Prepend MinGW bin to PATH & set FFLAGS=-Wno-tabs"]
        B3["Compile via Meson + Ninja:<br/>build\meson_build.bat (dynamic)<br/>build\meson_build.bat static (static runtime)"]
        B4["Output 6 Python C-extensions:<br/>line2d, sourcepanel2d, doubletpanel2d,<br/>vortexpanel2d, genass2d, superpose2d<br/>(*.cp313-win_amd64.pyd)"]
        B1 --> B2 --> B3 --> B4
    end

    subgraph S4["Phase 4: Preparing & Running Examples (scripts\)"]
        E1["Bootstrap runtime in Python driver:<br/>os.add_dll_directory(mingw64\bin)<br/>insert repo root into sys.path"]
        E2["Initialize shared COMMON constants:<br/>mod.constants.pi = np.pi<br/>mod.constants_d.pid = 0.0"]
        E3["Isolate outputs in run directory:<br/>mkdir runs\&lt;case&gt; && pushd runs\&lt;case&gt;<br/>..\..\.venv\Scripts\python.exe ..\..\scripts\&lt;run&gt;.py"]
        E4["Validate against analytical / reference data:<br/>1. Regression diff (fc /L)<br/>2. Finite-difference tangent check<br/>3. Physics benchmark (added mass, NACA 0012)"]
        E1 --> E2 --> E3 --> E4
    end

    S1 --> S2 --> S3 --> S4
```

### Key Validation Results

| Benchmark | Script / Log | Key Result |
|---|---|---|
| **Baseline parity** | `scripts/scr2_1.py` | `FC: no differences encountered` vs. `snapshots/runs/set0/forcemoment.dat` |
| **Added-mass circle** (Eq. 25) | `scripts/test_added_mass.py` / `addedMassTestDump.txt` | `2.168%`–`2.177%` error ($`N=60`$, $`R=1\text{–}10`$, $`A_0=0\text{–}1`$); Eulerian check `3.775e-15` |
| **Doublet steady circle** | `scripts/scr2_doublet.py` | Uniform diagonal `9.12075864`; `FX=1.21e-14`, `FY=2.29e-15`, `MOM=-1.12e-16` |
| **AD finite-difference check** | `scripts/test_vortex_doublet.py` / `vortexDoubletFDtestOutput.txt` | `sourcepanel_d`: `8.47e-10` / `2.88e-10`; `doubletpanel_d`: `1.13e-09` / `6.97e-11`; `vortexpanel_d`: `8.47e-10` / `1.36e-09` |
| **Steady NACA 0012** (Figs. 2–3) | `scripts/test_naca0012.py` / `NACA0012Output_afterRevision1.txt` | Hess–Smith (`cond=85.9`): $`C_l(8^\circ)=0.9611/0.9696`$, $`C_{p,\min}=-4.2163`$, $`C_l(16^\circ)=1.9033/1.9203`$, Kutta residual $`\le 8.88\times 10^{-16}`$ |
| **Oscillating NACA 0012** (Eq. 26 / Fig. 6) | `scripts/test_naca0012_osc.py` / `OscillatingNACA0012Outputs.txt` | $`\kappa=0.0808`$, period 3: $`\alpha \in [0.48^\circ, 5.30^\circ]`$, $`C_l \in [0.0991, 0.6004]`$, CCW loop width `+0.0856` |

## Building & Running (Windows `cmd.exe`)

```bat
:: Build all 6 extensions via single meson.build (dynamic or static runtime)
build\meson_build.bat
build\meson_build.bat static

:: Regenerate Tapenade 3.16 AD sources into ad\tapenade_3.16_raw\
build\run_tapenade_3_16.bat

:: Run NACA 0012 steady & oscillating validation cases
testNACA0012.bat
testNACA0012_osc.bat
```

More technical details are documented in `AIrevised/`:
- `REVISIONSTEPSANDREMEDIES.md` — chronological log of all issues and remedies
- `TASKFOLDER.md` & `TASKCODE.md` — Stage 1 & Stage 2 execution plans (completed)
- `BUILD_MIGRATION.md` — legacy `distutils` vs. modern `numpy.f2py --backend meson`
- `F2PY_MODULES_GUIDE.md` — wrapping Fortran 90 modules cleanly with F2PY

## Detailed AI Assistance

The revision workflow was carried out interactively between the repository author (running Windows `cmd.exe`, Anaconda Python 3.13, GCC/gfortran 15.2.0, and Tapenade 3.16 locally) and **Gemini**.

### Summary of User Prompts & Decisions
1. **Repository & planning scope:** Requested safe restructuring (`git mv`, zero deletions, `snapshots\` plural convention), preservation of original Tapenade 2.2.2 outputs alongside Tapenade 3.16, and separation of runtime outputs under `runs\<case>\`.
2. **Theory confirmation:** Provided all 14 pages of **UHUK-2008-078** (`page_0.png`–`page_13.jpg`) to confirm the fixed-frame Eulerian $`\partial\Phi/\partial t`$ Bernoulli equation, added-mass benchmark, and NACA 0012 steady/oscillating validation cases.
3. **Environment & `cmd.exe` workflow:** Executed all local Python, Meson/Ninja, and Tapenade 3.16 CLI commands in standard Command Prompt (`cmd.exe`), manually storing static single-`meson.build` binaries in `snapshots\compiled\set3_mesonsingle_static\`, and saved logs (`addedMassTestDump.txt`, `vortexDoubletFDtestOutput.txt`, `NACA0012Output.txt`, `NACA0012Output_afterRevision1.txt`, `OscillatingNACA0012Outputs.txt`, `tapenade_3_16_log.txt`).
4. **Iterative guidance & review:** Flagged Tapenade CLI `"no input"` / `"no file found"` errors, requested `REVISIONSTEPSANDREMEDIES.md` before follow-up items, approved switching the steady NACA 0012 script to Hess–Smith after diagnosing the vortex-panel checkerboard mode, and requested the Mermaid workflow diagrams and this `README.md`.

### Summary of AI Work Performed
- **Restructuring & documentation:** Authored `TASKFOLDER.md`, `TASKCODE.md`, `BUILD_MIGRATION.md`, `REVISIONSTEPSANDREMEDIES.md`, `F2PY_MODULES_GUIDE.md`, and this `README.md`.
- **Build & AD automation:** Created `build\build_all.bat` / `.ps1`, `build\meson.build`, `build\meson_options.txt`, `build\meson_build.bat` (dynamic and static modes), and `build\run_tapenade_3_16.bat` (resolving forward-slash path handling and Tapenade 3.16 `-head "proc(outputs)/(inputs)"` ordering). Diagnosed the Anaconda/MSYS64 `libwinpthread-1.dll` `clock_gettime64` clash and `-Wtabs` spam.
- **Python 3 / NumPy 2 porting & Fortran fixes:** Ported all 7 driver scripts (`panellib.py`, `easymesh.py`, `plotforcemoment.py`, `scr1.py`, `scr2.py`, `scr2_1.py`, `scr2_doublet.py`), repaired `scr2_doublet.py` to call `doubletpanel2d`, and fixed `panelsigmad = 0.0` in `genass2d.f90`, `zc` → `z` in `doubletpanel2d.f90` / `vortexpanel2d.f90`, and missing `zd` terms in `CONVORLOC_D`.
- **Verification & NACA 0012 validation:** Wrote `test_added_mass.py`, `test_vortex_doublet.py`, `test_naca0012.py` (diagnosing the pure constant-vortex Neumann odd–even mode and upgrading it to Hess–Smith), and `test_naca0012_osc.py` (Hess–Smith with Kelvin's theorem point-vortex wake shedding), plus the Tapenade 2.2.2 vs. 3.16 diff analysis.
