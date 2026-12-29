@echo off
setlocal
REM meson_build.bat — Single incremental Meson/Ninja build for all 6 F2PY extensions
REM Usage:
REM   build\meson_build.bat          (dynamic MinGW runtime DLLs, default)
REM   build\meson_build.bat static   (statically link gfortran/gcc/quadmath/winpthread)

set "MODE=%~1"
set "STATIC_OPT=false"
set "BUILDDIR=build\builddir_dyn"
if /I "%MODE%"=="static" (
    set "STATIC_OPT=true"
    set "BUILDDIR=build\builddir_static"
)

REM Put MSYS64 mingw64\bin first so cc1.exe loads matching libwinpthread-1.dll
set "PATH=C:\PF\msys64\mingw64\bin;%PATH%"
set "CC=gcc"
set "FC=gfortran"
set "MESON=.venv\Scripts\meson.exe"
set "PY=.venv\Scripts\python.exe"

if not exist "%MESON%" (
    echo ERROR: meson.exe not found at %MESON%
    exit /b 1
)

if not exist "%BUILDDIR%\build.ninja" (
    echo === Configuring %BUILDDIR% ^(static_runtime=%STATIC_OPT%^) ===
    "%MESON%" setup "%BUILDDIR%" build -Dstatic_runtime=%STATIC_OPT% || exit /b 1
) else (
    echo === Reusing existing %BUILDDIR% ===
)

echo.
echo === Compiling all 6 extensions ===
"%MESON%" compile -C "%BUILDDIR%" || exit /b 1

echo.
echo === Built .pyd files in %BUILDDIR% ===
dir /B "%BUILDDIR%\*.pyd"

echo.
echo === Verifying imports from %BUILDDIR% ===
set "PYTHONPATH=%BUILDDIR%"
"%PY%" -c "import line2d, sourcepanel2d, vortexpanel2d, doubletpanel2d, genass2d, superpose2d; print('All 6 Meson extensions imported OK')" || exit /b 1
