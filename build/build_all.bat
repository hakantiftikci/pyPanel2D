@echo off
setlocal
REM build_all.bat — Build all 6 Fortran F2PY extensions using Meson + Ninja
REM Run from the repository root in Command Prompt (cmd.exe).

set "PY=.venv\Scripts\python.exe"
if not exist "%PY%" (
    echo ERROR: Virtual environment Python not found at %PY%
    exit /b 1
)

set "SRC=src"
set "SIG=src\f2py_sig"

REM Put MSYS64 mingw64\bin FIRST on PATH so cc1.exe loads MSYS64's libwinpthread-1.dll
REM instead of an older one from Anaconda's Library\bin
set "PATH=C:\PF\msys64\mingw64\bin;%PATH%"
set "CC=gcc"
set "FC=gfortran"
set "FFLAGS=-Wno-tabs"

echo === Using Python ===
"%PY%" --version
"%PY%" -c "import numpy; print('numpy:', numpy.__version__)"

echo.
echo === 1/6: line2d ===
"%PY%" -m numpy.f2py -c --backend meson -m line2d "%SRC%\line2d.f90" || exit /b 1

echo.
echo === 2/6: sourcepanel2d ===
"%PY%" -m numpy.f2py -c --backend meson -m sourcepanel2d "%SRC%\sourcepanel2d.f90" "%SRC%\panelgeometryaux.f90" "%SRC%\panelgeometry_d.f90" || exit /b 1

echo.
echo === 3/6: vortexpanel2d ===
"%PY%" -m numpy.f2py -c --backend meson -m vortexpanel2d "%SRC%\vortexpanel2d.f90" "%SRC%\panelgeometryaux.f90" "%SRC%\panelgeometry_d.f90" || exit /b 1

echo.
echo === 4/6: doubletpanel2d ===
"%PY%" -m numpy.f2py -c --backend meson -m doubletpanel2d "%SRC%\doubletpanel2d.f90" "%SRC%\panelgeometryaux.f90" "%SRC%\panelgeometry_d.f90" || exit /b 1

echo.
echo === 5/6: genass2d ===
"%PY%" -m numpy.f2py -c --backend meson "%SIG%\genass2dmod.pyf" "%SRC%\genass2d.f90" || exit /b 1

echo.
echo === 6/6: superpose2d ===
"%PY%" -m numpy.f2py -c --backend meson "%SIG%\superpose2dmod.pyf" "%SRC%\superpose2d.f90" || exit /b 1

echo.
echo === Verifying imports ===
"%PY%" -c "import line2d, sourcepanel2d, vortexpanel2d, doubletpanel2d, genass2d, superpose2d; print('All 6 extensions imported OK')" || exit /b 1
echo.
echo Done.
