del .\tmp\*.*
f2py -c --build-dir .\tmp --fcompiler=gnu95 --compiler=mingw32 -m line2d line2d.f90
