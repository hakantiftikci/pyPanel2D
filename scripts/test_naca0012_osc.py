"""
test_naca0012_osc.py — UHUK-2008-078 Oscillating NACA 0012 (AGARD-R 702 CT1, Eq. 26 / Fig. 6)

Unsteady incompressible Hess-Smith panel method (sourcepanel2d + vortexpanel2d)
with Kelvin's theorem point-vortex wake shedding for a pitching NACA 0012 airfoil:

    alpha(t) = 2.89 deg + 2.41 deg * sin(omega * t)
    kappa = omega * c / (2 * U_inf) = 0.0808

(Note: UHUK-2008-078 Eq. 26 prints the inverted fraction 2*U_inf/(omega*c);
the standard reduced frequency kappa = omega*c/(2*U_inf) = 0.0808 is used here,
matching the Fig. 6 plot legend.)

Saves plots into the current working directory (run via testNACA0012_osc.bat).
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


def naca0012_nodes(n_panels=60, chord=1.0):
    """Cosine-clustered closed NACA 0012 ordered TE -> upper -> LE -> lower -> TE (CCW)."""
    n_half = n_panels // 2
    beta = np.linspace(0.0, np.pi, n_half + 1)
    xc = 0.5 * (1.0 - np.cos(beta))
    yt = 5.0 * 0.12 * (
        0.2969 * np.sqrt(xc)
        - 0.1260 * xc
        - 0.3516 * xc ** 2
        + 0.2843 * xc ** 3
        - 0.1036 * xc ** 4
    )
    xu, zu = xc[::-1], yt[::-1]
    xl, zl = xc[1:], -yt[1:]
    x = np.concatenate((xu, xl)) * chord
    z = np.concatenate((zu, zl)) * chord
    return np.column_stack((x, z))


def panel_geometry(nodes):
    p1 = nodes[:-1]
    p2 = nodes[1:]
    dp = p2 - p1
    lengths = np.linalg.norm(dp, axis=1)
    tangents = dp / lengths[:, None]
    normals_out = np.column_stack((tangents[:, 1], -tangents[:, 0]))
    midpoints = 0.5 * (p1 + p2)
    return midpoints, tangents, normals_out, lengths


def point_vortex_vel(xv, zv, xp, zp, gamma):
    """Point vortex velocity matching vortexpanel2d CCW circulation sign convention."""
    dx = xp - xv
    dz = zp - zv
    r2 = dx * dx + dz * dz + 1.0e-12
    fac = gamma / (2.0 * np.pi * r2)
    return fac * dz, -fac * dx


def build_body_matrices(nodes, eps_n=1.0e-9):
    mid, tan, nor_out, lengths = panel_geometry(nodes)
    n_panels = len(mid)
    unit = np.array([1.0], dtype=np.float64)

    Vs = np.zeros((n_panels, n_panels, 2), dtype=np.float64)
    Vv = np.zeros((n_panels, n_panels, 2), dtype=np.float64)
    for i in range(n_panels):
        p_col = mid[i] + eps_n * nor_out[i]
        for j in range(n_panels):
            g_j = nodes[j:j + 2]
            vel_s, _ = sourcepanel2d.sourcepanel(g_j, unit, p_col)
            vel_v, _ = vortexpanel2d.vortexpanel(g_j, unit, p_col)
            Vs[i, j] = vel_s
            Vv[i, j] = vel_v

    Vv_sum = np.sum(Vv, axis=1)
    A_base = np.zeros((n_panels + 1, n_panels + 1), dtype=np.float64)
    for i in range(n_panels):
        for j in range(n_panels):
            A_base[i, j] = np.dot(Vs[i, j], nor_out[i])
        A_base[i, n_panels] = np.dot(Vv_sum[i], nor_out[i])
    for j in range(n_panels):
        A_base[n_panels, j] = (
            np.dot(Vs[0, j], tan[0]) + np.dot(Vs[n_panels - 1, j], tan[n_panels - 1])
        )
    A_base[n_panels, n_panels] = (
        np.dot(Vv_sum[0], tan[0]) + np.dot(Vv_sum[n_panels - 1], tan[n_panels - 1])
    )
    return mid, tan, nor_out, lengths, A_base


def main():
    chord = 1.0
    U_inf = 1.0
    kappa = 0.0808
    omega = 2.0 * kappa * U_inf / chord
    T = 2.0 * np.pi / omega
    a0_deg, a1_deg = 2.89, 2.41
    n_panels = 60
    n_per_period = 60
    n_periods = 3
    dt = T / n_per_period
    n_steps = n_per_period * n_periods
    pivot = np.array([0.25 * chord, 0.0], dtype=np.float64)

    nodes_ref = naca0012_nodes(n_panels=n_panels, chord=chord)
    mid_ref, tan_ref, nor_ref, lengths, A_base = build_body_matrices(nodes_ref)
    perim = float(np.sum(lengths))

    wake_x = []
    wake_z = []
    wake_g = []
    Gamma_prev = 0.0

    t_norm = np.zeros(n_steps, dtype=np.float64)
    alphas = np.zeros(n_steps, dtype=np.float64)
    cls_kj = np.zeros(n_steps, dtype=np.float64)

    for k in range(n_steps):
        t = k * dt
        alpha_deg = a0_deg + a1_deg * np.sin(omega * t)
        alpha = np.deg2rad(alpha_deg)
        adot = np.deg2rad(a1_deg) * omega * np.cos(omega * t)
        c, s = np.cos(alpha), np.sin(alpha)
        R = np.array([[c, s], [-s, c]], dtype=np.float64)
        R_T = R.T
        dR = adot * np.array([[-s, c], [-c, -s]], dtype=np.float64)

        mid_in = (mid_ref - pivot) @ R_T + pivot
        te_in = (np.array([chord, 0.0]) - pivot) @ R_T + pivot

        x_new = te_in[0] + 0.35 * U_inf * dt
        z_new = te_in[1]

        for w in range(len(wake_x)):
            wake_x[w] += U_inf * dt

        u_new_n = np.zeros(n_panels, dtype=np.float64)
        for i in range(n_panels):
            vx, vz = point_vortex_vel(x_new, z_new, mid_in[i, 0], mid_in[i, 1], 1.0)
            u_new_n[i] = np.dot(R_T @ np.array([vx, vz]), nor_ref[i])
        vx0, vz0 = point_vortex_vel(x_new, z_new, mid_in[0, 0], mid_in[0, 1], 1.0)
        vxN, vzN = point_vortex_vel(x_new, z_new, mid_in[-1, 0], mid_in[-1, 1], 1.0)
        u_new_kutta = (
            np.dot(R_T @ np.array([vx0, vz0]), tan_ref[0])
            + np.dot(R_T @ np.array([vxN, vzN]), tan_ref[-1])
        )

        # Enforce Kelvin's theorem: g_new = -(gamma * perim - Gamma_prev)
        A = A_base.copy()
        A[:n_panels, n_panels] -= perim * u_new_n
        A[n_panels, n_panels] -= perim * u_new_kutta

        b = np.zeros(n_panels + 1, dtype=np.float64)
        v_rel_0 = None
        v_rel_N = None
        for i in range(n_panels):
            v_surf_in = dR @ (mid_ref[i] - pivot)
            v_wake_in = np.zeros(2, dtype=np.float64)
            for w in range(len(wake_x)):
                vx, vz = point_vortex_vel(
                    wake_x[w], wake_z[w], mid_in[i, 0], mid_in[i, 1], wake_g[w]
                )
                v_wake_in[0] += vx
                v_wake_in[1] += vz
            v_new_prev = np.array(
                point_vortex_vel(x_new, z_new, mid_in[i, 0], mid_in[i, 1], Gamma_prev)
            )
            v_rhs_b = R_T @ (np.array([U_inf, 0.0]) - v_surf_in + v_wake_in + v_new_prev)
            b[i] = -np.dot(v_rhs_b, nor_ref[i])
            if i == 0:
                v_rel_0 = v_rhs_b
            elif i == n_panels - 1:
                v_rel_N = v_rhs_b
        b[n_panels] = -(np.dot(v_rel_0, tan_ref[0]) + np.dot(v_rel_N, tan_ref[-1]))

        sol = np.linalg.solve(A, b)
        gamma = sol[n_panels]
        Gamma_body = gamma * perim
        g_new = -(Gamma_body - Gamma_prev)

        wake_x.append(x_new)
        wake_z.append(z_new)
        wake_g.append(g_new)
        Gamma_prev = Gamma_body

        t_norm[k] = t / T
        alphas[k] = alpha_deg
        cls_kj[k] = 2.0 * Gamma_body / (U_inf * chord)

    sl = slice(-n_per_period, None)
    a_last = alphas[sl]
    cl_last = cls_kj[sl]
    t_last = t_norm[sl]

    print(f"=== Oscillating NACA 0012 (AGARD-R 702 CT1, kappa={kappa}, N={n_panels}) ===")
    print(f"Periods: {n_periods}, steps/period: {n_per_period}, dt: {dt:.4f}")
    print(f"Period 3 alpha range : [{a_last.min():.2f}, {a_last.max():.2f}] deg")
    print(f"Period 3 Cl_KJ range : [{cl_last.min():.4f}, {cl_last.max():.4f}]")
    print(f"Mean alpha ascending : alpha={a_last[0]:.2f} deg, Cl={cl_last[0]:.4f}")
    print(f"Mean alpha descending: alpha={a_last[n_per_period // 2]:.2f} deg, Cl={cl_last[n_per_period // 2]:.4f}")
    print(f"Loop width (desc-asc): {cl_last[n_per_period // 2] - cl_last[0]:+.4f}")

    # Hysteresis loop plot (Cl vs alpha)
    plt.figure(figsize=(6.5, 4.5))
    plt.plot(a_last, cl_last, "o-", ms=3, label=rf"Hess-Smith + wake (period {n_periods}, $\kappa={kappa}$)")
    a_line = np.linspace(a_last.min(), a_last.max(), 50)
    plt.plot(a_line, 2.0 * np.pi * np.sin(np.deg2rad(a_line)), ":", color="k", label=r"Steady thin airfoil ($2\pi\sin\alpha$)")
    plt.xlabel(r"$\alpha$ (deg)")
    plt.ylabel(r"$C_l$ (KJ)")
    plt.title(r"Oscillating NACA 0012 Hysteresis Loop (AGARD-R 702 CT1)")
    plt.grid(True, alpha=0.4)
    plt.legend()
    plt.tight_layout()
    plt.savefig("naca0012_osc_cl.png", dpi=150)
    plt.close()

    # Time history plot (period 3)
    plt.figure(figsize=(6.5, 4.5))
    plt.plot(t_last, cl_last, "-", label=r"$C_l(t)$ (KJ)")
    plt.xlabel("t / T")
    plt.ylabel(r"$C_l$")
    plt.title(r"Oscillating NACA 0012 Lift History (Period 3)")
    plt.grid(True, alpha=0.4)
    plt.legend()
    plt.tight_layout()
    plt.savefig("naca0012_osc_history.png", dpi=150)
    plt.close()

    print("\nSaved naca0012_osc_cl.png and naca0012_osc_history.png")


if __name__ == "__main__":
    main()
