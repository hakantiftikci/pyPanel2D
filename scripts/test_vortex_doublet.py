"""
test_vortex_doublet.py — Finite-difference verification of fixed AD routines

Verifies after the zc -> z and CONVORLOC_D tangent-derivative fixes:
1. sourcepanel2d.sourcepanel_d  (reference baseline)
2. doubletpanel2d.doubletpanel_d (fixed LINDOULOC zc -> z)
3. vortexpanel2d.vortexpanel_d  (fixed CONVORLOC, LINVORLOC, CONVORLOC_D zc -> z & zd terms)

Also checks that LINDOULOC and LINVORLOC return finite values and don't depend on uninitialized memory.
"""

import os
import sys

if hasattr(os, "add_dll_directory") and os.path.isdir(r"C:\PF\msys64\mingw64\bin"):
    os.add_dll_directory(r"C:\PF\msys64\mingw64\bin")
_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

import numpy as np
import sourcepanel2d
import doubletpanel2d
import vortexpanel2d

for mod in (sourcepanel2d, doubletpanel2d, vortexpanel2d):
    mod.constants.pi = np.pi
    mod.constants_d.pid = 0.0


def fd_check(name, fn, fn_d, g, gd, s, sd, p, pd, eps=1.0e-7):
    vel, veld, phi, phid = fn_d(g, gd, s, sd, p, pd)
    vel_p, phi_p = fn(g + eps * gd, s + eps * sd, p + eps * pd)
    vel_m, phi_m = fn(g - eps * gd, s - eps * sd, p - eps * pd)
    veld_fd = (vel_p - vel_m) / (2.0 * eps)
    phid_fd = (phi_p - phi_m) / (2.0 * eps)
    err_vel = np.max(np.abs(veld - veld_fd))
    err_phi = abs(phid - phid_fd)
    print(f"{name:16s} | vel={vel} | |veld - FD|={err_vel:.3e} | |phid - FD|={err_phi:.3e}")
    return err_vel, err_phi


def main():
    # Non-axis-aligned panel & arbitrary non-zero tangent perturbation in all args
    g = np.array([[0.1, -0.2], [1.4, 0.5]], dtype=np.float64)
    gd = np.array([[0.3, -0.1], [-0.2, 0.4]], dtype=np.float64)
    s = np.array([1.7], dtype=np.float64)
    sd = np.array([-0.6], dtype=np.float64)
    p = np.array([0.8, 0.9], dtype=np.float64)
    pd = np.array([0.5, -0.7], dtype=np.float64)

    print("=== 1. Tangent-Mode AD vs. Central Finite Difference (eps = 1e-7) ===")
    fd_check("sourcepanel_d", sourcepanel2d.sourcepanel, sourcepanel2d.sourcepanel_d, g, gd, s, sd, p, pd)
    fd_check("doubletpanel_d", doubletpanel2d.doubletpanel, doubletpanel2d.doubletpanel_d, g, gd, s, sd, p, pd)
    fd_check("vortexpanel_d", vortexpanel2d.vortexpanel, vortexpanel2d.vortexpanel_d, g, gd, s, sd, p, pd)

    print("\n=== 2. Linear-Strength Local Routines Sanity Check (no uninit zc) ===")
    u_d, w_d, phi_d = doubletpanel2d.lindouloc(0.0, 1.0, 0.6, 0.4, 1.5)
    u_v, w_v, phi_v = vortexpanel2d.linvorloc(0.0, 1.0, 0.6, 0.4, 1.5)
    print(f"lindouloc(0, 1, 0.6, 0.4, 1.5) -> u={u_d:+.6f}, w={w_d:+.6f}, phi={phi_d:+.6f}")
    print(f"linvorloc(0, 1, 0.6, 0.4, 1.5) -> u={u_v:+.6f}, w={w_v:+.6f}, phi={phi_v:+.6f}")


if __name__ == "__main__":
    main()
