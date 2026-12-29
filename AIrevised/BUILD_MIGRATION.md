# BUILD_MIGRATION.md — Legacy `distutils`/F2PY Builds vs. Modern Meson/F2PY

This document compares the repository's legacy Windows `.bat` build workflow against the modern `numpy.f2py` + **Meson** backend targeting your master Python installation at `C:\PF\anaconda3`.

## 1. Why the Old Build Scripts No Longer Work
NumPy **2.x** (and Python 3.12+) removed `numpy.distutils`, which previously drove `--fcompiler=gnu95 --compiler=mingw32` inside `f2py`. Since NumPy 1.26+, the default and supported F2PY build backend is **Meson** (`--backend meson`), paired with **Ninja** and a Fortran/C compiler (`gfortran` + `gcc`).

## 2. Exact Legacy Build Commands (Archived in `build\legacy_bat\`)

### Signature Generation (`.pyf`)
- `analyse_genass2d.bat`:
  ```bat
  f2py -m genass2d -h genass2d.pyf --overwrite-signature genass2d.f90
  ```
- `analyse_superpose2d.bat`:
  ```bat
  f2py -m superpose2d -h superpose2d.pyf --overwrite-signature superpose2d.f90
  ```

### Extension Compilation (`.pyd`)
- `make_line2d.bat`:
  ```bat
  del .\tmp\*.*
  f2py -c --build-dir .\tmp --fcompiler=gnu95 --compiler=mingw32 -m line2d line2d.f90
  ```
- `make_panelkinds.bat`:
  ```bat
  del .\tmp\*.*
  f2py -c --build-dir .\tmp --fcompiler=gnu95 --compiler=mingw32 -m sourcepanel2d sourcepanel2d.f90 panelgeometryaux.f90 panelgeometry_d.f90
  f2py -c --build-dir .\tmp --fcompiler=gnu95 --compiler=mingw32 -m vortexpanel2d vortexpanel2d.f90 panelgeometryaux.f90 panelgeometry_d.f90
  f2py -c --build-dir .\tmp --fcompiler=gnu95 --compiler=mingw32 -m doubletpanel2d doubletpanel2d.f90 panelgeometryaux.f90 panelgeometry_d.f90
  ```
- `make_genass2d.bat`:
  ```bat
  del .\tmp\*.*
  f2py --build-dir .\tmp --fcompiler=gnu95 --compiler=mingw32 -c genass2dmod.pyf genass2d.f90
  ```
- `make_superpose.bat`:
  ```bat
  del .\tmp\*.*
  f2py --build-dir .\tmp --fcompiler=gnu95 --compiler=mingw32 -c superpose2dmod.pyf superpose2d.f90
  ```

## 3. Old vs. New Comparison

| Aspect | Legacy Build (`distutils`) | Modern Build (`meson`) |
|---|---|---|
| Python target | Legacy Python 2 / old `.venv` | `C:\PF\anaconda3\python.exe` |
| Backend | `numpy.distutils` (removed in NumPy 2 / Py 3.12+) | `--backend meson` (uses `meson` + `ninja`) |
| Compiler flags | `--fcompiler=gnu95 --compiler=mingw32` | Auto-detected via `FC`/`CC` env vars (or `--fc` / Meson native file) |
| Build directory | `.\tmp` wiped on every script run | Reusable out-of-tree Meson build dir (incremental rebuilds) |
| Signature generation | `f2py -m <mod> -h <file>.pyf --overwrite-signature ...` | Unchanged (`python -m numpy.f2py -m <mod> -h ...`) |
| Multi-module builds | Separate `.bat` calls per module | Either `f2py --backend meson` per module or a single `meson.build` |

## 4. Short Description of Meson Usage
**Meson** is a fast, cross-platform meta-build system that configures a project into a dedicated build directory and generates **Ninja** build rules to compile C/Fortran extensions.
- **Role with F2PY**: When you pass `--backend meson` to `numpy.f2py`, F2PY writes a temporary `meson.build` file, invokes `meson setup` + `meson compile` (via Ninja), and emits the Python extension (`.pyd` on Windows).
- **Standalone `meson.build` option**: For a multi-extension repo like `genpanellib_revise` (6 modules), writing a single `build\meson.build` lets you compile all extensions in one incremental step (`meson setup builddir` once, then `meson compile -C builddir` after edits) instead of regenerating temporary Meson projects six times.
- **Windows compiler note**: Meson works cleanly with MinGW-w64 (`gcc` + `gfortran`) on `PATH` or via `conda-forge` toolchain packages inside Anaconda.

## 5. General Migration Steps (Using `C:\PF\anaconda3`)

### Step 1: Verify Tools in Anaconda
Run from PowerShell (or Anaconda Prompt):

```powershell
$PY = "C:\PF\anaconda3\python.exe"
& $PY --version
& $PY -c "import numpy; print(numpy.__version__)"
& $PY -m pip show meson ninja
where.exe gfortran gcc ninja meson
```

If `meson` or `ninja` is missing in `C:\PF\anaconda3`, install them via `conda` (preferred) or `pip`:

```powershell
# Preferred in Anaconda:
conda install -c conda-forge meson ninja

# Or with pip inside C:\PF\anaconda3:
& $PY -m pip install meson ninja
```

*(Ensure a matching 64-bit `gfortran` and `gcc`, e.g., MSYS2 MinGW-w64 or conda-forge `m2w64-gcc` / `m2w64-gcc-fortran`, are on `PATH`.)*

### Step 2: Regenerate Signatures (Only When Fortran Signatures Change)
```powershell
$PY = "C:\PF\anaconda3\python.exe"
& $PY -m numpy.f2py -m genass2d -h .\src\f2py_sig\genass2d.pyf --overwrite-signature .\src\genass2d.f90
& $PY -m numpy.f2py -m superpose2d -h .\src\f2py_sig\superpose2d.pyf --overwrite-signature .\src\superpose2d.f90
```
*(Keep the custom `genass2dmod.pyf` and `superpose2dmod.pyf` intact—only diff newly generated `.pyf` files against them.)*

### Step 3: Compile Modules with F2PY + Meson Backend
Quick one-to-one replacement for the old `.bat` scripts (dropping `--fcompiler` / `--compiler` and using `--backend meson`):

```powershell
$PY = "C:\PF\anaconda3\python.exe"
$SRC = ".\src"

# 1. line2d
& $PY -m numpy.f2py -c --backend meson -m line2d "$SRC\line2d.f90"

# 2. panel element kinds
& $PY -m numpy.f2py -c --backend meson -m sourcepanel2d "$SRC\sourcepanel2d.f90" "$SRC\panelgeometryaux.f90" "$SRC\panelgeometry_d.f90"
& $PY -m numpy.f2py -c --backend meson -m vortexpanel2d "$SRC\vortexpanel2d.f90" "$SRC\panelgeometryaux.f90" "$SRC\panelgeometry_d.f90"
& $PY -m numpy.f2py -c --backend meson -m doubletpanel2d "$SRC\doubletpanel2d.f90" "$SRC\panelgeometryaux.f90" "$SRC\panelgeometry_d.f90"

# 3. assembly & superposition (using modified .pyf signatures)
& $PY -m numpy.f2py -c --backend meson "$SRC\f2py_sig\genass2dmod.pyf" "$SRC\genass2d.f90"
& $PY -m numpy.f2py -c --backend meson "$SRC\f2py_sig\superpose2dmod.pyf" "$SRC\superpose2d.f90"
```

### Step 4: Verify Imports in `C:\PF\anaconda3`
```powershell
& $PY -c "import line2d, sourcepanel2d, vortexpanel2d, doubletpanel2d, genass2d, superpose2d; print('All 6 extensions imported OK')"
```

### Step 5: Optional Upgrade to a Single `meson.build`
Once Step 3 succeeds, we can wrap all 6 targets into a single `build\meson.build` (or `pyproject.toml` with `meson-python`) during Stage 2 for one-command incremental rebuilds:

```powershell
meson setup builddir
meson compile -C builddir
```

## 6. Note on Toolchain Selection
If you have multiple Python environments or MinGW installs on `PATH`, set `CC` and `FC` explicitly in the same PowerShell session before calling `f2py --backend meson`:

```powershell
$env:CC = "gcc"
$env:FC = "gfortran"
```
