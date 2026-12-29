del .\tmp\*.*
f2py --build-dir .\tmp --fcompiler=gnu95 --compiler=mingw32 -c genass2dmod.pyf genass2d.f90
