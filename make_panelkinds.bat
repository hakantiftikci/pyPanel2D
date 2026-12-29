del .\tmp\*.*
f2py -c --build-dir .\tmp --fcompiler=gnu95 --compiler=mingw32 -m sourcepanel2d sourcepanel2d.f90 panelgeometryaux.f90 panelgeometry_d.f90
f2py -c --build-dir .\tmp --fcompiler=gnu95 --compiler=mingw32 -m vortexpanel2d vortexpanel2d.f90 panelgeometryaux.f90 panelgeometry_d.f90 
f2py -c --build-dir .\tmp --fcompiler=gnu95 --compiler=mingw32 -m doubletpanel2d doubletpanel2d.f90 panelgeometryaux.f90 panelgeometry_d.f90

