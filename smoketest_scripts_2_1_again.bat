pushd runs\scr2_1_baseline
..\..\.venv\Scripts\python.exe ..\..\scripts\scr2_1.py
popd
fc /L snapshots\runs\set0\forcemoment.dat runs\scr2_1_baseline\forcemoment.dat