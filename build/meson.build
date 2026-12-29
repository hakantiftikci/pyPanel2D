project('genpanellib', 'c', 'fortran',
  version: '0.1',
  meson_version: '>=1.1.0',
  default_options: ['buildtype=release', 'warning_level=1']
)

py_mod = import('python')
py = py_mod.find_installation(pure: false)
py_dep = py.dependency()

fc = meson.get_compiler('fortran')
cc = meson.get_compiler('c')

# Silence legacy tab indentation warnings in Fortran 90 sources
f_args = fc.get_supported_arguments(['-Wno-tabs'])
c_args = cc.get_supported_arguments(['-fno-strict-aliasing'])

# Optional static linking of MinGW gfortran/gcc runtime libraries
# (python313.dll itself always remains dynamically linked)
link_args = []
if get_option('static_runtime')
  link_args += fc.get_supported_link_arguments([
    '-static-libgfortran',
    '-static-libgcc',
  ])
  if host_machine.system() == 'windows'
    # Prefer static quadmath/winpthread when available without breaking dynamic Python DLL link
    link_args += ['-Wl,-Bstatic', '-lquadmath', '-lwinpthread', '-Wl,-Bdynamic']
  endif
endif

# Locate NumPy and F2PY headers dynamically from the active Python installation
incdir_numpy = run_command(py,
  ['-c', 'import numpy; print(numpy.get_include())'],
  check: true
).stdout().strip()

incdir_f2py = run_command(py,
  ['-c', 'import numpy.f2py; print(numpy.f2py.get_include())'],
  check: true
).stdout().strip()

inc_np = include_directories(incdir_numpy, incdir_f2py)
fortranobject_c = incdir_f2py / 'fortranobject.c'

src_root = meson.current_source_dir() / '..' / 'src'
sig_root = src_root / 'f2py_sig'

# ---------------------------------------------------------------------------
# 1. line2d (no COMMON blocks -> only line2dmodule.c)
# ---------------------------------------------------------------------------
line2d_src = [src_root / 'line2d.f90']
line2d_gen = custom_target('line2d_f2py',
  input: line2d_src,
  output: ['line2dmodule.c'],
  command: [py, '-m', 'numpy.f2py', '-m', 'line2d', '--lower', '@INPUT@',
            '--build-dir', '@OUTDIR@']
)
py.extension_module('line2d',
  [line2d_gen, fortranobject_c, line2d_src],
  include_directories: inc_np,
  dependencies: py_dep,
  c_args: c_args,
  fortran_args: f_args,
  link_args: link_args,
  link_language: 'fortran',
  install: false
)

# ---------------------------------------------------------------------------
# 2-4. sourcepanel2d, vortexpanel2d, doubletpanel2d
#      (COMMON /constants/ & /constants_d/ -> emit *-f2pywrappers.f)
# ---------------------------------------------------------------------------
geom_aux = [
  src_root / 'panelgeometryaux.f90',
  src_root / 'panelgeometry_d.f90',
]

foreach mod : ['sourcepanel2d', 'vortexpanel2d', 'doubletpanel2d']
  mod_src = [src_root / (mod + '.f90')] + geom_aux
  mod_gen = custom_target(mod + '_f2py',
    input: mod_src,
    output: [mod + 'module.c', mod + '-f2pywrappers.f'],
    command: [py, '-m', 'numpy.f2py', '-m', mod, '--lower', '@INPUT@',
              '--build-dir', '@OUTDIR@']
  )
  py.extension_module(mod,
    [mod_gen, fortranobject_c, mod_src],
    include_directories: inc_np,
    dependencies: py_dep,
    c_args: c_args,
    fortran_args: f_args,
    link_args: link_args,
    link_language: 'fortran',
    install: false
  )
endforeach

# ---------------------------------------------------------------------------
# 5. genass2d (custom callback signature genass2dmod.pyf)
# ---------------------------------------------------------------------------
genass2d_pyf = sig_root / 'genass2dmod.pyf'
genass2d_src = [src_root / 'genass2d.f90']
genass2d_gen = custom_target('genass2d_f2py',
  input: [genass2d_pyf],
  output: ['genass2dmodule.c'],
  command: [py, '-m', 'numpy.f2py', '@INPUT@', '--build-dir', '@OUTDIR@']
)
py.extension_module('genass2d',
  [genass2d_gen, fortranobject_c, genass2d_src],
  include_directories: inc_np,
  dependencies: py_dep,
  c_args: c_args,
  fortran_args: f_args,
  link_args: link_args,
  link_language: 'fortran',
  install: false
)

# ---------------------------------------------------------------------------
# 6. superpose2d (custom callback signature superpose2dmod.pyf)
# ---------------------------------------------------------------------------
superpose2d_pyf = sig_root / 'superpose2dmod.pyf'
superpose2d_src = [src_root / 'superpose2d.f90']
superpose2d_gen = custom_target('superpose2d_f2py',
  input: [superpose2d_pyf],
  output: ['superpose2dmodule.c'],
  command: [py, '-m', 'numpy.f2py', '@INPUT@', '--build-dir', '@OUTDIR@']
)
py.extension_module('superpose2d',
  [superpose2d_gen, fortranobject_c, superpose2d_src],
  include_directories: inc_np,
  dependencies: py_dep,
  c_args: c_args,
  fortran_args: f_args,
  link_args: link_args,
  link_language: 'fortran',
  install: false
)
