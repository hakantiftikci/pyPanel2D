REM 1. Default dynamic MinGW runtime -> build\builddir_dyn\
build\meson_build.bat > build\meson_dyn_log.txt 2>&1

REM 2. Optional static MinGW runtime -> build\builddir_static\
build\meson_build.bat static > build\meson_static_log.txt 2>&1