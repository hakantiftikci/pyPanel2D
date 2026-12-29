@echo off
setlocal
REM run_tapenade_3_16.bat — Regenerate all 7 AD routines with Tapenade 3.16 CLI
REM Keeps original Tapenade 2.2.2 outputs untouched in ad\tapenade_2.2.2_orig\
REM Run from the repository root in Command Prompt (cmd.exe).

set "TAPENADE=C:\Works\libs\tapenade_3.16\bin\tapenade.bat"
if not exist "%TAPENADE%" (
    echo ERROR: Tapenade 3.16 not found at %TAPENADE%
    echo Edit TAPENADE path at the top of this script if your wrapper is named differently.
    exit /b 1
)

set "SRC=src"
set "OUT=ad\tapenade_3.16_raw"

for %%D in (AD_line2d AD_line2d_d AD_sourcepanel AD_doubletpanel AD_vortexpanel AD_assgen2d AD_superpose2d) do (
    if not exist "%OUT%\%%D" mkdir "%OUT%\%%D"
)

echo === 1/7: linegeo ===
call "%TAPENADE%" -d -head "linegeo(t v)/(tangent length normal point)" -O "%OUT%\AD_line2d" "%SRC%\line2d.f90" || exit /b 1

echo.
echo === 2/7: linegeo_d (2nd derivative) ===
call "%TAPENADE%" -d -head "linegeo_d(t v vd td)/(pointd normald tangentd lengthd)" -O "%OUT%\AD_line2d_d" "%OUT%\AD_line2d\linegeo_d.f90" || exit /b 1

echo.
echo === 3/7: sourcepanel ===
call "%TAPENADE%" -d -head "sourcepanel(g p sigma)/(vel phi)" -O "%OUT%\AD_sourcepanel" "%SRC%\sourcepanel2d.f90" "%SRC%\panelgeometryaux.f90" || exit /b 1

echo.
echo === 4/7: doubletpanel ===
call "%TAPENADE%" -d -head "doubletpanel(g p mu)/(vel phi)" -O "%OUT%\AD_doubletpanel" "%SRC%\doubletpanel2d.f90" "%SRC%\panelgeometryaux.f90" || exit /b 1

echo.
echo === 5/7: vortexpanel ===
call "%TAPENADE%" -d -head "vortexpanel(g p gamma)/(vel phi)" -O "%OUT%\AD_vortexpanel" "%SRC%\vortexpanel2d.f90" "%SRC%\panelgeometryaux.f90" || exit /b 1

echo.
echo === 6/7: assgen (expect AD09 callback notes) ===
call "%TAPENADE%" -d -head "assgen(sigma nodes dnodes)/(a b)" -O "%OUT%\AD_assgen2d" "%SRC%\genass2d.f90" || exit /b 1

echo.
echo === 7/7: superpose (expect AD09 callback notes) ===
call "%TAPENADE%" -d -head "superpose(sigma nodes prob)/(vel phi)" -O "%OUT%\AD_superpose2d" "%SRC%\superpose2d.f90" || exit /b 1

echo.
echo Done. Outputs saved in %OUT%\
echo Originals remain untouched in ad\tapenade_2.2.2_orig\
