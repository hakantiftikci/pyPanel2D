"""
test_naca0012.py — UHUK-2008-078 NACA 0012 Validation (Figs. 2 and 3)

Validates the fixed sourcepanel2d and vortexpanel2d extensions using the
well-conditioned Hess-Smith formulation (constant-strength source on each
panel + one uniform vortex strength gamma over all panels, with the Kutta
condition vt_0 + vt_{N-1} = 0 at the trailing edge):

1. Steady NACA 0012 lift curve Cl vs alpha (0..16 deg, Fig. 2)
2. Steady NACA 0012 Cp distribution at alpha = 8 deg (Fig. 3)

All plots are saved into the current working directory
(run via pushd runs\\naca0012_validation).
"""

import os
import sys

if hasattr(os, "add_dll_directory") and os.path.isdir(r"C:\PF\msys64\mingw64\bin"):
    os.add_dll_directory(r"C:\PF\msys64\mingw64\bin")
_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

import numpy as np
import matplotlib.pyplot as plt
import sourcepanel2d
import vortexpanel2d

sourcepanel2d.constants.pi = np.pi
sourcepanel2d.constants_d.pid = 0.0
vortexpanel2d.constants.pi = np.pi
vortexpanel2d.constants_d.pid = 0.0


def naca0012_nodes(n_panels=80, chord=1.0):
    """Cosine-clustered closed NACA 0012 ordered TE -> upper -> LE -> lower -> TE (CCW)."""
    n_half = n_panels // 2
    beta = np.linspace(0.0, np.pi, n_half + 1)
    xc = 0.5 * (1.0 - np.cos(beta))  # 0 (LE) -> 1 (TE)
    # Closed trailing-edge coefficient (-0.1036)
    yt = 5.0 * 0.12 * (
        0.2969 * np.sqrt(xc)
        - 0.1260 * xc
        - 0.3516 * xc ** 2
        + 0.2843 * xc ** 3
        - 0.1036 * xc ** 4
    )
    # Upper surface: TE -> LE (x decreasing)
    xu = xc[::-1]
    zu = yt[::-1]
    # Lower surface: LE -> TE (x increasing), skipping duplicate LE point
    xl = xc[1:]
    zl = -yt[1:]
    x = np.concatenate((xu, xl)) * chord
    z = np.concatenate((zu, zl)) * chord
    return np.column_stack((x, z))


def panel_geometry(nodes):
    p1 = nodes[:-1]
    p2 = nodes[1:]
    dp = p2 - p1
    lengths = np.linalg.norm(dp, axis=1)
    tangents = dp / lengths[:, None]
    # For CCW ordering, (ty, -tx) points outward
    normals_out = np.column_stack((tangents[:, 1], -tangents[:, 0]))
    midpoints = 0.5 * (p1 + p2)
    return midpoints, tangents, normals_out, lengths


def build_hess_smith_system(nodes, eps_n=1.0e-9):
    """Precompute unit-strength source/vortex velocity matrices and (N+1)x(N+1) system matrix."""
    mid, tan, nor_out, lengths = panel_geometry(nodes)
    n_panels = len(mid)
    unit_strength = np.array([1.0], dtype=np.float64)

    Vs = np.zeros((n_panels, n_panels, 2), dtype=np.float64)
    Vv = np.zeros((n_panels, n_panels, 2), dtype=np.float64)

    for i in range(n_panels):
        p_col = mid[i] + eps_n * nor_out[i]
        for j in range(n_panels):
            g_j = nodes[j:j + 2]
            vel_s, _ = sourcepanel2d.sourcepanel(g_j, unit_strength, p_col)
            vel_v, _ = vortexpanel2d.vortexpanel(g_j, unit_strength, p_col)
            Vs[i, j] = vel_s
            Vv[i, j] = vel_v

    # Unknowns: [sigma_0, ..., sigma_{N-1}, gamma]
    A = np.zeros((n_panels + 1, n_panels + 1), dtype=np.float64)
    for i in range(n_panels):
        for j in range(n_panels):
            A[i, j] = np.dot(Vs[i, j], nor_out[i])
        A[i, n_panels] = np.dot(np.sum(Vv[i], axis=0), nor_out[i])

    # Kutta condition at trailing edge: vt_0 + vt_{N-1} = 0
    # (panel 0 runs TE->upper, panel N-1 runs lower->TE)
    for j in range(n_panels):
        A[n_panels, j] = (
            np.dot(Vs[0, j], tan[0]) + np.dot(Vs[n_panels - 1, j], tan[n_panels - 1])
        )
    A[n_panels, n_panels] = (
        np.dot(np.sum(Vv[0], axis=0), tan[0])
        + np.dot(np.sum(Vv[n_panels - 1], axis=0), tan[n_panels - 1])
    )

    return {
        "mid": mid,
        "tan": tan,
        "nor_out": nor_out,
        "lengths": lengths,
        "Vs": Vs,
        "Vv": Vv,
        "A": A,
    }


def solve_hess_smith(sys_data, alpha_deg, U_inf=1.0):
    """Solve Hess-Smith system for a given angle of attack."""
    mid = sys_data["mid"]
    tan = sys_data["tan"]
    nor_out = sys_data["nor_out"]
    lengths = sys_data["lengths"]
    Vs = sys_data["Vs"]
    Vv = sys_data["Vv"]
    A = sys_data["A"]
    n_panels = len(mid)

    alpha = np.deg2rad(alpha_deg)
    u_inf_vec = U_inf * np.array([np.cos(alpha), np.sin(alpha)], dtype=np.float64)

    b = np.zeros(n_panels + 1, dtype=np.float64)
    for i in range(n_panels):
        b[i] = -np.dot(u_inf_vec, nor_out[i])
    b[n_panels] = -(np.dot(u_inf_vec, tan[0]) + np.dot(u_inf_vec, tan[n_panels - 1]))

    sol = np.linalg.solve(A, b)
    sigma = sol[:n_panels]
    gamma = sol[n_panels]

    vt = np.zeros(n_panels, dtype=np.float64)
    Cp = np.zeros(n_panels, dtype=np.float64)
    for i in range(n_panels):
        v_tot = u_inf_vec + sigma @ Vs[i] + gamma * np.sum(Vv[i], axis=0)
        vt[i] = np.dot(v_tot, tan[i])
        Cp[i] = 1.0 - np.dot(v_tot, v_tot) / (U_inf ** 2)

    Gamma = gamma * np.sum(lengths)
    # Force integral from Cp: F = -integral Cp * n_out dS
    fx = -np.sum(Cp * nor_out[:, 0] * lengths)
    fz = -np.sum(Cp * nor_out[:, 1] * lengths)
    cl_press = -fx * np.sin(alpha) + fz * np.cos(alpha)
    cl_kj = 2.0 * abs(Gamma) / U_inf * np.sign(alpha if alpha != 0 else 1.0)
    if alpha_deg == 0.0:
        cl_kj = 2.0 * Gamma / U_inf

    return {
        "mid": mid,
        "nor_out": nor_out,
        "lengths": lengths,
        "sigma": sigma,
        "gamma": gamma,
        "vt": vt,
        "Cp": Cp,
        "cl_press": cl_press,
        "cl_kj": cl_kj,
        "Gamma": Gamma,
        "kutta_res": vt[0] + vt[-1],
    }


def main():
    n_panels = 80
    nodes = naca0012_nodes(n_panels=n_panels, chord=1.0)
    sys_data = build_hess_smith_system(nodes)
    cond_a = np.linalg.cond(sys_data["A"])

    print(f"=== 1. Steady NACA 0012 Lift Curve (N = {n_panels}, Hess-Smith) [Fig. 2] ===")
    print(f"cond(A) = {cond_a:.2e}")
    print(f"{'alpha':>6s} | {'Cl_press':>10s} | {'Cl_KJ':>10s} | {'2*pi*sin(a)':>11s} | {'Cp_min':>10s} | {'vt_sum':>10s}")
    print("-" * 72)

    alphas = [0, 2, 4, 6, 8, 10, 12, 14, 16]
    cl_press_list = []
    cl_kj_list = []
    res_8 = None

    for a in alphas:
        r = solve_hess_smith(sys_data, float(a), U_inf=1.0)
        cl_th = 2.0 * np.pi * np.sin(np.deg2rad(a))
        print(
            f"{a:6.1f} | {r['cl_press']:10.4f} | {r['cl_kj']:10.4f} | "
            f"{cl_th:11.4f} | {np.min(r['Cp']):10.4f} | {r['kutta_res']:+10.2e}"
        )
        cl_press_list.append(r["cl_press"])
        cl_kj_list.append(r["cl_kj"])
        if a == 8:
            res_8 = r

    # Save Fig. 2 equivalent
    plt.figure(figsize=(6.5, 4.5))
    plt.plot(alphas, cl_press_list, "o-", label="Hess-Smith (pressure int.)")
    plt.plot(alphas, cl_kj_list, "s--", label="Hess-Smith (KJ)")
    a_fine = np.linspace(0, 16, 100)
    plt.plot(a_fine, 2.0 * np.pi * np.sin(np.deg2rad(a_fine)), ":", color="k", label=r"Thin airfoil ($2\pi\sin\alpha$)")
    plt.xlabel(r"$\alpha$ (deg)")
    plt.ylabel(r"$C_l$")
    plt.title(f"NACA 0012 Steady Lift Curve (N={n_panels}, Hess-Smith)")
    plt.grid(True, alpha=0.4)
    plt.legend()
    plt.tight_layout()
    plt.savefig("naca0012_cl.png", dpi=150)
    plt.close()

    # Save Fig. 3 equivalent (alpha = 8 deg)
    plt.figure(figsize=(6.5, 4.5))
    plt.plot(res_8["mid"][:, 0], res_8["Cp"], "o-", ms=4, label=r"Hess-Smith ($\alpha=8^\circ$)")
    plt.gca().invert_yaxis()
    plt.xlabel("x/c")
    plt.ylabel(r"$C_p$")
    plt.title(r"NACA 0012 $C_p$ Distribution at $\alpha = 8^\circ$ (Hess-Smith)")
    plt.grid(True, alpha=0.4)
    plt.legend()
    plt.tight_layout()
    plt.savefig("naca0012_cp8.png", dpi=150)
    plt.close()

    print("\nSaved naca0012_cl.png and naca0012_cp8.png")


if __name__ == "__main__":
    main()
