set "PATH=C:\PF\msys64\mingw64\bin;%PATH%"
set "FFLAGS=-Wno-tabs"
set CC=gcc
set FC=gfortran
.venv\Scripts\python.exe -m numpy.f2py -c --backend meson -m line2d src\line2d.f90
.venv\Scripts\python.exe -c "import line2d; print(line2d.__file__)"