# F2PY_MODULES_GUIDE.md — Wrapping Fortran 90 Modules with F2PY

This guide summarizes how modern `numpy.f2py` (NumPy 2.x + Meson) wraps **Fortran 90 modules**, illustrated with the repository's own `snapshots\discarded\panelmodule.f90` (where `!module Panel2d` / `!contains` were commented out in the legacy workflow).

## 1. How F2PY Exposes a Fortran 90 Module to Python
When a `.f90` file wraps subroutines and data inside a `module`:

```fortran
module panel_constants
    implicit none
    integer, parameter :: wp = kind(1.0d0)
    real(wp), parameter :: pi = acos(-1.0_wp)
end module panel_constants

module panel_kernels
    use panel_constants, only: wp, pi
    implicit none
    private
    public :: linegeo, sourcepanel
contains
    subroutine linegeo(v, n, t, length, point, tangent, normal)
        ...
    end subroutine linegeo
end module panel_kernels
```

F2PY maps each **Fortran module** to a **nested attribute on the Python extension module**:

```python
import genpanellib_mod
length, pt, tan, nor = genpanellib_mod.panel_kernels.linegeo(v, t)
pi_val = genpanellib_mod.panel_constants.pi
```

### Why `snapshots\discarded\panelmodule.f90` Had `!module Panel2d` Commented Out
In legacy F2PY + Tapenade 2.2.2, keeping everything in a single module triggered three friction points that are much cleaner today:
1. **`COMMON /constants/` vs. `parameter`**: Replacing `COMMON /constants/ pi` with `real(wp), parameter :: pi = acos(-1.0_wp)` inside a module removes `COMMON /constants_d/` from Tapenade outputs and eliminates the need to set `sourcepanel2d.constants.pi = np.pi` from Python.
2. **External callbacks inside module procedures**: Using **explicit `abstract interface`** blocks (or passing `procedure(f_iface)`) works cleanly in modern Fortran 90/2003, though **F2PY still requires `.pyf` signature files** when a subroutine accepts a Python function as a callback (as in `genass2dmod.pyf` / `superpose2dmod.pyf`).
3. **Private helper routines**: Marking internal routines `private` (and exposing only `public` API routines) prevents F2PY from generating unnecessary wrappers for every helper (`CONSOULOC`, `CONDOULOC`, etc.).

## 2. Building Module-Based Fortran with Meson + F2PY
With Meson, order matters **only** for `.mod` dependencies — and Meson's built-in Fortran dependency scanner (`Scanning target ... for modules`) handles `.mod` compilation order automatically:

```meson
panel_mod_src = [
  src_root / 'panel_constants.f90',
  src_root / 'panel_kernels.f90',
]
panel_mod_gen = custom_target('panel_mod_f2py',
  input: panel_mod_src,
  output: ['panel_modmodule.c', 'panel_mod-f2pywrappers2.f90'],
  command: [py, '-m', 'numpy.f2py', '-m', 'panel_mod', '--lower',
            '@INPUT@', '--build-dir', '@OUTDIR@']
)
py.extension_module('panel_mod',
  [panel_mod_gen, fortranobject_c, panel_mod_src],
  include_directories: inc_np,
  dependencies: py_dep,
  fortran_args: f_args,
  link_language: 'fortran',
)
```

> **Key difference vs. F77/free subroutines:** When Fortran code contains `module ... contains`, F2PY emits **`<mod>-f2pywrappers2.f90`** (free-form Fortran 90 wrapper file) instead of `<mod>-f2pywrappers.f`. Make sure `output:` in `custom_target` lists `-f2pywrappers2.f90`.

## 3. Practical Limitations to Keep in Mind
- **Derived types (`type :: Panel`)**: F2PY cannot natively pass arbitrary Fortran derived types directly across the Python/C boundary. Keep the Python-facing API in flat numeric arrays (`real(wp), intent(in) :: nodes(:,:)`) and use derived types only *internally* if desired.
- **Assumed-shape arrays (`(:)`)**: F2PY supports them inside module procedures via `f2pywrappers2.f90`, **but** explicit-shape arrays (`nodes(nnodes, 2)`) remain slightly faster and more predictable across Tapenade + F2PY.
- **Callbacks to Python**: Still require explicit `.pyf` signatures (`use __user__routines`)—or, even simpler for a pure panel library, keep the assembly loop calling Fortran panel kernels directly by an integer `panel_kind` selector (`1=source`, `2=doublet`, `3=vortex`) to avoid Python↔Fortran callback overhead altogether.

## 4. Recommended Pattern for Future Refactoring
If you eventually modernize `src\*.f90` into modules:
1. Move `pi` into a `panel_constants` module as a `parameter` (drops `COMMON /constants/` and `constants_d`).
2. Keep flat array arguments (`REAL(wp)`) on public F2PY entry points.
3. Replace Python callback arguments in `assgen_d` / `superpose_d` with an integer `panel_kind` selector (`SELECT CASE`), giving both cleaner Tapenade 3.16 differentiation (zero `AD09` callback warnings!) and faster runtime without Python trampoline calls.
4. Only use `f2pywrappers2.f90` in `build\meson.build` once a file actually declares `module ... contains`.
