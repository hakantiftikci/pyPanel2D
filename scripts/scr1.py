import os, sys
if hasattr(os, "add_dll_directory") and os.path.isdir(r"C:\PF\msys64\mingw64\bin"):
    os.add_dll_directory(r"C:\PF\msys64\mingw64\bin")
_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

import genass2d
import line2d
import sourcepanel2d
import vortexpanel2d
import doubletpanel2d
import numpy

ARRAY = numpy.array

print(dir(genass2d))
print(dir(line2d))
print(dir(sourcepanel2d))
print(dir(vortexpanel2d))
print(dir(doubletpanel2d))

print(genass2d.assgen_d.__doc__)

print(line2d.linegeo.__doc__)
print(line2d.linegeo_d.__doc__)
print(line2d.linegeo_d_d.__doc__)


print(sourcepanel2d.sourcepanel_d.__doc__)
print(vortexpanel2d.vortexpanel_d.__doc__)
print(doubletpanel2d.doubletpanel_d.__doc__)


v = ARRAY([[0,0],[1,0]], numpy.float64)
vd = ARRAY([[1,0],[1,0]], numpy.float64)
vdd = ARRAY([[1,0],[1,0]], numpy.float64)

vd0 = vd
t = 0.5
td0 = 0.0
td = td0
tdd = 0.0

nv = 2

length,lengthd,lengthdd,\
point,pointd,pointdd,\
tangent,tangentd,tangentdd,\
normal,normald,normaldd = line2d.linegeo_d_d(v,vd0,vd,vdd,t,td0,td,tdd)

sigma = ARRAY([1.0])
sigmad = ARRAY([0.0])
p = ARRAY([1,1])
pd = ARRAY([1,0])

sourcepanel2d.constants.pi = numpy.pi
sourcepanel2d.constants_d.pid = 0
vel,veld,phi,phid = sourcepanel2d.sourcepanel_d(v,vd,sigma,sigmad,p,pd) #,[ng,nsigma]

