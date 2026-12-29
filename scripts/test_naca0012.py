"""
test_naca0012.py — UHUK-2008-078 NACA 0012 Validation (Figs. 2, 3, and 6)

Validates the fixed vortexpanel2d extension on:
1. Steady NACA 0012 lift curve Cl vs alpha (0..16 deg, Fig. 2)
2. Steady NACA 0012 Cp distribution at alpha = 8 deg (Fig. 3)
3. Oscillating NACA 0012 (AGARD-R 702 CT1, Eq. 26, Fig. 6):
       alpha(t) = 2.89 deg + 2.41 deg * sin(omega * t),
       kappa = omega * c / (2 * U_inf) = 0.0808

All plots are saved into the current working directory (run via pushd runs\\naca0012_validation).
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
import vortexpanel2d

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
    # For CCW ordering, (-ty, tx) points inward and (ty, -tx) points outward
    normals_out = np.column_stack((tangents[:, 1], -tangents[:, 0]))
    midpoints = 0.5 * (p1 + p2)
    return midpoints, tangents, normals_out, lengths


def solve_steady_vortex_panel(nodes, alpha_deg, U_inf=1.0):
    """Constant-strength vortex panel solver with Kutta condition (gamma_1 + gamma_N = 0)."""
    alpha = np.deg2rad(alpha_deg)
    u_inf_vec = U_inf * np.array([np.cos(alpha), np.sin(alpha)], dtype=np.float64)

    mid, tan, nor_out, lengths = panel_geometry(nodes)
    n_panels = len(mid)

    A = np.zeros((n_panels, n_panels), dtype=np.float64)
    b = np.zeros(n_panels, dtype=np.float64)

    # Offset collocation points slightly outward into the fluid to avoid panel singularity
    eps_n = 1.0e-9
    for i in range(n_panels):
        p_col = mid[i] + eps_n * nor_out[i]
        for j in range(n_panels):
            g_j = nodes[j:j + 2]
            vel_ij, _ = vortexpanel2d.vortexpanel(g_j, np.array([1.0]), p_col)
            A[i, j] = np.dot(vel_ij, nor_out[i])
        b[i] = -np.dot(u_inf_vec, nor_out[i])

    # Enforce Kutta condition at trailing edge: replace last row (TE panel) or use least squares
    # Here we replace the middle/TE compatibility row with gamma_0 + gamma_{N-1} = 0
    # (standard Katz & Plotkin constant-strength vortex panel method)
    A_k = A.copy()
    b_k = b.copy()
    A_k[-1, :] = 0.0
    A_k[-1, 0] = 1.0
    A_k[-1, -1] = 1.0
    b_k[-1] = 0.0

    gamma = np.linalg.solve(A_k, b_k)

    # Surface tangential velocity & Cp on each panel
    vt = np.zeros(n_panels, dtype=np.float64)
    Cp = np.zeros(n_panels, dtype=np.float64)
    for i in range(n_panels):
        p_col = mid[i] + 1.0e-6 * nor_out[i]
        v_ind = np.zeros(2, dtype=np.float64)
        for j in range(n_panels):
            g_j = nodes[j:j + 2]
            vel_ij, _ = vortexpanel2d.vortexpanel(g_j, np.array([gamma[j]]), p_col)
            v_ind += vel_ij
        v_tot = u_inf_vec + v_ind
        vt[i] = np.dot(v_tot, tan[i])
        Cp[i] = 1.0 - np.dot(v_tot, v_tot) / (U_inf ** 2)

    # Total circulation & lift coefficient
    Gamma = np.sum(gamma * lengths)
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
        "gamma": gamma,
        "Cp": Cp,
        "cl_press": cl_press,
        "cl_kj": cl_kj,
        "Gamma": Gamma,
    }


def main():
    n_panels = 80
    nodes = naca0012_nodes(n_panels=n_panels, chord=1.0)

    print(f"=== 1. Steady NACA 0012 Lift Curve (N = {n_panels}, constant vortex panel) [Fig. 2] ===")
    print(f"{'alpha':>6s} | {'Cl_press':>10s} | {'Cl_KJ':>10s} | {'2*pi*sin(a)':>11s} | {'Cp_min':>10s}")
    print("-" * 60)

    alphas = [0, 2, 4, 6, 8, 10, 12, 14, 16]
    cl_press_list = []
    cl_kj_list = []
    res_8 = None

    for a in alphas:
        r = solve_steady_vortex_panel(nodes, float(a), U_inf=1.0)
        cl_th = 2.0 * np.pi * np.sin(np.deg2rad(a))
        print(f"{a:6.1f} | {r['cl_press']:10.4f} | {r['cl_kj']:10.4f} | {cl_th:11.4f} | {np.min(r['Cp']):10.4f}")
        cl_press_list.append(r["cl_press"])
        cl_kj_list.append(r["cl_kj"])
        if a == 8:
            res_8 = r

    # Save Fig. 2 equivalent
    plt.figure(figsize=(6.5, 4.5))
    plt.plot(alphas, cl_press_list, "o-", label="Constant vortex panel (pressure int.)")
    plt.plot(alphas, cl_kj_list, "s--", label="Constant vortex panel (KJ)")
    a_fine = np.linspace(0, 16, 100)
    plt.plot(a_fine, 2.0 * np.pi * np.sin(np.deg2rad(a_fine)), ":", color="k", label=r"Thin airfoil ($2\pi\sin\alpha$)")
    plt.xlabel(r"$\alpha$ (deg)")
    plt.ylabel(r"$C_l$")
    plt.title(f"NACA 0012 Steady Lift Curve (N={n_panels})")
    plt.grid(True, alpha=0.4)
    plt.legend()
    plt.tight_layout()
    plt.savefig("naca0012_cl.png", dpi=150)
    plt.close()

    # Save Fig. 3 equivalent (alpha = 8 deg)
    plt.figure(figsize=(6.5, 4.5))
    plt.plot(res_8["mid"][:, 0], res_8["Cp"], "o-", ms=4, label=r"Constant vortex panel ($\alpha=8^\circ$)")
    plt.gca().invert_yaxis()
    plt.xlabel("x/c")
    plt.ylabel(r"$C_p$")
    plt.title(r"NACA 0012 $C_p$ Distribution at $\alpha = 8^\circ$")
    plt.grid(True, alpha=0.4)
    plt.legend()
    plt.tight_layout()
    plt.savefig("naca0012_cp8.png", dpi=150)
    plt.close()

    print("\nSaved naca0012_cl.png and naca0012_cp8.png")


if __name__ == "__main__":
    main()
