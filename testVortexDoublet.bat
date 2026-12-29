rem .venv\Scripts\python.exe scripts\test_vortex_doublet.py

mkdir runs\scr2_doublet_test
pushd runs\scr2_doublet_test
..\..\.venv\Scripts\python.exe ..\..\scripts\scr2_doublet.py
popd