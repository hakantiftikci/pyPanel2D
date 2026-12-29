# build_all.ps1 — Build all 6 Fortran F2PY extensions using Meson + Ninja
# Run from the repository root with .venv activated (or directly in PowerShell).

$ErrorActionPreference = "Stop"

$PY = ".\.venv\Scripts\python.exe"
if (-not (Test-Path $PY)) {
    throw "Virtual environment Python not found at $PY"
}

$SRC = ".\src"
$SIG = ".\src\f2py_sig"

# Ensure Meson/F2PY picks up MSYS64 MinGW-w64 compilers
$env:CC = "gcc"
$env:FC = "gfortran"

Write-Host "=== Using Python ==="
& $PY --version
& $PY -c "import numpy; print('numpy:', numpy.__version__)"

Write-Host "`n=== 1/6: line2d ==="
& $PY -m numpy.f2py -c --backend meson -m line2d "$SRC\line2d.f90"

Write-Host "`n=== 2/6: sourcepanel2d ==="
& $PY -m numpy.f2py -c --backend meson -m sourcepanel2d "$SRC\sourcepanel2d.f90" "$SRC\panelgeometryaux.f90" "$SRC\panelgeometry_d.f90"

Write-Host "`n=== 3/6: vortexpanel2d ==="
& $PY -m numpy.f2py -c --backend meson -m vortexpanel2d "$SRC\vortexpanel2d.f90" "$SRC\panelgeometryaux.f90" "$SRC\panelgeometry_d.f90"

Write-Host "`n=== 4/6: doubletpanel2d ==="
& $PY -m numpy.f2py -c --backend meson -m doubletpanel2d "$SRC\doubletpanel2d.f90" "$SRC\panelgeometryaux.f90" "$SRC\panelgeometry_d.f90"

Write-Host "`n=== 5/6: genass2d ==="
& $PY -m numpy.f2py -c --backend meson "$SIG\genass2dmod.pyf" "$SRC\genass2d.f90"

Write-Host "`n=== 6/6: superpose2d ==="
& $PY -m numpy.f2py -c --backend meson "$SIG\superpose2dmod.pyf" "$SRC\superpose2d.f90"

Write-Host "`n=== Verifying imports ==="
& $PY -c "import line2d, sourcepanel2d, vortexpanel2d, doubletpanel2d, genass2d, superpose2d; print('All 6 extensions imported OK')"
