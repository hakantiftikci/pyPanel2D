"""
test_added_mass.py — UHUK-2008-078 Eq. (25) / Figs. 4-5 Validation Test

Validates:
1. Accelerating 2D circle added-mass force (60 equal panels, rho = 1):
       F_x_theory = -rho * a_dot * pi * R^2,   F_z_theory = 0
   - Sweep 1: Acceleration U_dot in [0.0, 0.2, 0.4, 0.6, 0.8, 1.0] at R = 1.0 (Fig. 4)
   - Sweep 2: Radius R in [1.0, 2.0, 5.0, 10.0] at U_dot = 1.0 (Fig. 5)
2. Eulerian vs. material derivative identity for superpose_d:
       phid(probd=v) == phid(probd=0) + vel . v
3. Panel normal orientation check (outward vs. inward) for the Cp/force sign audit.
"""

import os
import sys

if hasattr(os, "add_dll_directory") and os.path.isdir(r"C:\PF\msys64\mingw64\bin"):
    os.add_dll_directory(r"C:\PF\msys64\mingw64\bin")
_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

import numpy as np
import genass2d
import superpose2d
import line2d
import panellib
import sourcepanel2d

sourcepanel2d.constants.pi = np.pi
sourcepanel2d.constants_d.pid = 0.0


def solve_circle_added_mass(radius, U0, A0, n_panels=60, rho=1.0, check_chain_rule=False):
    N = n_panels + 1
    theta = np.linspace(0.0, 2.0 * np.pi, N)
    nodes_local = np.column_stack((radius * np.cos(theta), radius * np.sin(theta)))

    connect = np.zeros((n_panels, 2), dtype=int)
    connect[:, 0] = np.arange(n_panels)
    connect[:, 1] = np.mod(connect[:, 0] + 1, N)
    connect += 1

    iloaded = np.arange(1, n_panels + 1, dtype=int)
    iloader = np.arange(1, n_panels + 1, dtype=int)

    nnodeper = 2
    tloaded = 0.5
    dtloaded = 0.0
    ddtloaded = 0.0

    # Pure linear motion along +x: pref = 0, vref = (U0, 0, 0), aref = (A0, 0, 0)
    pref = np.array([0.0, 0.0, 0.0], dtype=np.float64)
    vref = np.array([U0, 0.0, 0.0], dtype=np.float64)
    aref = np.array([A0, 0.0, 0.0], dtype=np.float64)
    omega = np.array([0.0, 0.0, 0.0], dtype=np.float64)
    alpha = np.array([0.0, 0.0, 0.0], dtype=np.float64)
    gref = np.array([0.0, 0.0, 0.0], dtype=np.float64)
    DCM = np.eye(3, dtype=np.float64)

    nodes_3d, dnodes_3d, ddnodes_3d = panellib.computeNodeVelocities(
        DCM, pref, vref, aref, omega, alpha, gref, panellib.XZ2XYZ(nodes_local)
    )
    NODES = panellib.XYZ2XZ(nodes_3d)
    dNODES = panellib.XYZ2XZ(dnodes_3d)
    ddNODES = panellib.XYZ2XZ(ddnodes_3d)

    sigma_init = np.ones((n_panels, 1), dtype=np.float64)
    sigmad_init = np.zeros((n_panels, 1), dtype=np.float64)

    fgeometry = line2d.linegeo_d_d
    finfluence = sourcepanel2d.sourcepanel_d

    # Small normal offset into the fluid (same convention as scr2.py)
    PVAL, dPVAL, ddPVAL, TVAL, dTVAL, ddTVAL, NVAL, dNVAL, ddNVAL, LVAL = (
        panellib.panelsGeometry(NODES, dNODES, ddNODES, connect, iloaded, tloaded, dtloaded, ddtloaded, fgeometry)
    )
    radial_dot = np.mean(np.sum(PVAL * NVAL, axis=1) / radius)
    outward_sign = 1.0 if radial_dot > 0.0 else -1.0
    N_out = outward_sign * NVAL

    # Match scr2.py perturbation sign (-1e-10 for assembly, -1e-4 for evaluation)
    perturbnor_ass = -1.0e-10
    perturbnor_eval = -1.0e-4

    A, Ad, b, bd = genass2d.assgen_d(
        NODES, dNODES, dNODES, ddNODES,
        connect, nnodeper, nnodeper,
        iloaded, iloader,
        tloaded, dtloaded,
        sigma_init, sigmad_init,
        fgeometry, finfluence,
        0.0, perturbnor_ass,
    )

    sigma = np.linalg.solve(A, b)
    sigmad = np.linalg.solve(A, bd - np.dot(Ad, sigma))

    prob = PVAL + perturbnor_eval * NVAL
    dprob = dPVAL + perturbnor_eval * dNVAL

    # Eulerian derivative: probd = 0
    vel, veld, phi, phid_euler = superpose2d.superpose_d(
        finfluence, NODES, dNODES, connect, iloader, sigma, sigmad, prob, 0.0 * dprob, nnodeper
    )

    # Eq. (18) & Eq. (25): p - p_inf = -rho * (0.5 * |vel|^2 + dphi/dt)
    # Force on body = - integral (p - p_inf) * n_out dS = +rho * integral (0.5*|vel|^2 + dphi/dt) * n_out dS
    # Note: for a body accelerating in +x, fluid pushes back in -x (reaction force = -rho * A0 * pi * R^2).
    dp_minus = 0.5 * np.sum(vel ** 2, axis=1) + phid_euler  # = (p_inf - p) / rho
    Fx_scr2_sign = np.sum(dp_minus * NVAL[:, 0] * LVAL) * rho
    Fy_scr2_sign = np.sum(dp_minus * NVAL[:, 1] * LVAL) * rho

    # Consistent outward-normal Bernoulli force: F_on_body = -integral (p - p_inf) n_out dS = +integral (p_inf - p) n_out dS
    Fx_out = np.sum(dp_minus * N_out[:, 0] * LVAL) * rho
    Fy_out = np.sum(dp_minus * N_out[:, 1] * LVAL) * rho

    chain_err = None
    if check_chain_rule:
        vel_m, veld_m, phi_m, phid_mat = superpose2d.superpose_d(
            finfluence, NODES, dNODES, connect, iloader, sigma, sigmad, prob, dprob, nnodeper
        )
        convective = np.sum(vel * dprob, axis=1)
        chain_err = np.max(np.abs(phid_mat - (phid_euler + convective)))

    return {
        "Fx_out": Fx_out,
        "Fy_out": Fy_out,
        "Fx_scr2": Fx_scr2_sign,
        "Fy_scr2": Fy_scr2_sign,
        "radial_dot": radial_dot,
        "chain_err": chain_err,
    }


def main():
    print("=== 1. Material vs. Eulerian Derivative Check (probd = 0) ===")
    res0 = solve_circle_added_mass(radius=1.0, U0=2.0, A0=1.0, n_panels=60, check_chain_rule=True)
    print(f"mean((P - pref) . NVAL / R) = {res0['radial_dot']:+.6f}  "
          f"({'outward' if res0['radial_dot'] > 0 else 'inward'} NVAL)")
    print(f"max |phid(probd=v) - (phid(probd=0) + vel.v)| = {res0['chain_err']:.3e}")

    print("\n=== 2. Acceleration Sweep (R = 1.0, N = 60, U0 = 0.0) [Fig. 4] ===")
    print(f"{'A0':>6s} | {'Fx_theory':>12s} | {'Fx_out':>12s} | {'Fx_scr2':>12s} | {'|err| %':>9s}")
    print("-" * 63)
    for A0 in [0.0, 0.2, 0.4, 0.6, 0.8, 1.0]:
        r = solve_circle_added_mass(radius=1.0, U0=0.0, A0=A0, n_panels=60)
        fx_th = -1.0 * A0 * np.pi * (1.0 ** 2)
        err_pct = 0.0 if fx_th == 0.0 else 100.0 * abs(r["Fx_out"] - fx_th) / abs(fx_th)
        print(f"{A0:6.2f} | {fx_th:12.5f} | {r['Fx_out']:12.5f} | {r['Fx_scr2']:12.5f} | {err_pct:8.3f}%")

    print("\n=== 3. Radius Sweep (A0 = 1.0, N = 60, U0 = 0.0) [Fig. 5] ===")
    print(f"{'R':>6s} | {'Fx_theory':>12s} | {'Fx_out':>12s} | {'Fx_scr2':>12s} | {'|err| %':>9s}")
    print("-" * 63)
    for R in [1.0, 2.0, 5.0, 10.0]:
        r = solve_circle_added_mass(radius=R, U0=0.0, A0=1.0, n_panels=60)
        fx_th = -1.0 * 1.0 * np.pi * (R ** 2)
        err_pct = 100.0 * abs(r["Fx_out"] - fx_th) / abs(fx_th)
        print(f"{R:6.2f} | {fx_th:12.5f} | {r['Fx_out']:12.5f} | {r['Fx_scr2']:12.5f} | {err_pct:8.3f}%")


if __name__ == "__main__":
    main()
