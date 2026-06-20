"""
Local pygame recipe override for Bunny Feeding Frenzy.

Builds **pygame-ce 2.4.1** instead of the stock p4a recipe's upstream
pygame 2.1.0.  Two reasons:

1. Fixes the on-device crash. Upstream pygame 2.1.x's Android Setup compiled
   the `surface` module from `surface.c alphablit.c surface_fill.c` but OMITTED
   the `simd_*_avx2.c` sources that *define* `pg_has_avx2` (surface_fill.c only
   *references* it).  Result on ARM: `dlopen failed: cannot locate symbol
   "pg_has_avx2" referenced by surface.so` -> every pygame submodule fails to
   import -> `pygame.display` unavailable -> app dies on launch.  pygame-ce's
   Setup.Android.SDL2.in compiles the SIMD sources into the surface/transform
   modules, so the symbol is self-contained.

2. ABI-correct + matches desktop. The desktop build already uses pygame-ce;
   2.4.1's PyPI sdist ships Cython-3.0.0-generated `_sdl2/*.c` (ABI-safe for
   Python 3.11/3.12), so no Cython step is needed and there's no 3.10-ABI
   problem like pygame 2.1.0 had.

We use the **PyPI sdist** (not the GitHub archive) because the sdist contains
the pre-generated `_sdl2/*.c`; the GitHub archive ships only `.pyx` and would
need a Cython 3 cythonize step.

SETUPTOOLS_USE_DISTUTILS=stdlib is kept: setuptools 80+ removed CCompiler APIs
that pygame's Setup-based setup.py still relies on.
"""

from os.path import join

from pythonforandroid.recipe import CompiledComponentsPythonRecipe
from pythonforandroid.toolchain import current_directory


class Pygame2Recipe(CompiledComponentsPythonRecipe):
    version = '2.4.1'
    # PyPI sdist (ships pre-generated Cython _sdl2/*.c). p4a renames the
    # extracted `pygame-ce-2.4.1/` folder to the recipe name `pygame`.
    url = ('https://files.pythonhosted.org/packages/dc/b1/'
           '64fffc2c8664497ae82b2afb4f5efe0130d38b39f2d25af0288c4261df3e/'
           'pygame-ce-{version}.tar.gz')

    site_packages_name = 'pygame'
    name = 'pygame'

    depends = ['sdl2', 'sdl2_image', 'sdl2_mixer', 'sdl2_ttf', 'setuptools', 'jpeg', 'png']
    call_hostpython_via_targetpython = False  # Due to setuptools
    install_in_hostpython = False

    def prebuild_arch(self, arch):
        with current_directory(self.get_build_dir(arch.arch)):
            setup_template = open(join("buildconfig", "Setup.Android.SDL2.in")).read()
            env = self.get_recipe_env(arch)
            env['ANDROID_ROOT'] = join(self.ctx.ndk.sysroot, 'usr')

            png = self.get_recipe('png', self.ctx)
            png_lib_dir = join(png.get_build_dir(arch.arch), '.libs')
            png_inc_dir = png.get_build_dir(arch)

            jpeg = self.get_recipe('jpeg', self.ctx)
            jpeg_inc_dir = jpeg_lib_dir = jpeg.get_build_dir(arch.arch)

            sdl_mixer_includes = ""
            sdl2_mixer_recipe = self.get_recipe('sdl2_mixer', self.ctx)
            for include_dir in sdl2_mixer_recipe.get_include_dirs(arch):
                sdl_mixer_includes += f"-I{include_dir} "

            sdl2_image_includes = ""
            sdl2_image_recipe = self.get_recipe('sdl2_image', self.ctx)
            for include_dir in sdl2_image_recipe.get_include_dirs(arch):
                sdl2_image_includes += f"-I{include_dir} "

            setup_file = setup_template.format(
                sdl_includes=(
                    " -I" + join(self.ctx.bootstrap.build_dir, 'jni', 'SDL', 'include') +
                    " -L" + join(self.ctx.bootstrap.build_dir, "libs", str(arch)) +
                    " -L" + png_lib_dir + " -L" + jpeg_lib_dir + " -L" + arch.ndk_lib_dir_versioned),
                sdl_ttf_includes="-I"+join(self.ctx.bootstrap.build_dir, 'jni', 'SDL2_ttf'),
                sdl_image_includes=sdl2_image_includes,
                sdl_mixer_includes=sdl_mixer_includes,
                jpeg_includes="-I"+jpeg_inc_dir,
                png_includes="-I"+png_inc_dir,
                freetype_includes=""
            )
            open("Setup", "w").write(setup_file)

    def get_recipe_env(self, arch):
        env = super().get_recipe_env(arch)
        env['USE_SDL2'] = '1'
        env["PYGAME_CROSS_COMPILE"] = "TRUE"
        env["PYGAME_ANDROID"] = "TRUE"
        # Force setuptools >= 60 to use stdlib distutils rather than its
        # bundled distutils; stdlib distutils still has CCompiler.dry_run
        # and the module-level ccompiler.spawn that pygame's setup.py
        # depends on (bundled distutils removed these in setuptools 80+).
        env["SETUPTOOLS_USE_DISTUTILS"] = "stdlib"
        # Suppress the x86-only `-mavx2` flag when cross-compiling for ARM.
        # pygame-ce's setup.py decides to add `-mavx2` to the simd_*_avx2.c
        # files from platform.machine() -- which is the x86_64 BUILD HOST, not
        # the aarch64 target -- so clang errors: "unsupported option '-mavx2'
        # for target 'aarch64-linux-android24'".  Its only opt-out is the
        # macOS guard `MAC_ARCH != "arm64"`, so we set MAC_ARCH=arm64 to take
        # that path.  The AVX2 sources still compile (their pg_has_avx2() is
        # defined outside the __AVX2__ guard and returns 0), so the symbol that
        # upstream pygame 2.1.x was missing is present; only the unused AVX2
        # fast-paths are compiled out, which is correct on ARM.
        env["MAC_ARCH"] = "arm64"
        return env


recipe = Pygame2Recipe()
