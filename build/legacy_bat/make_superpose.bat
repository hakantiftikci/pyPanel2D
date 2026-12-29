del .\tmp\*.*
rem f2py -c --build-dir .\tmp --fcompiler=gnu95 --compiler=mingw32 -m superpose2d superpose2d.f90
f2py --build-dir .\tmp --fcompiler=gnu95 --compiler=mingw32 -c superpose2dmod.pyf superpose2d.f90

