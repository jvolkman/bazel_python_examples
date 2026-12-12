# Linking an sdist against a Bazel `cc_library` with rules_pycross 2.3.0

This module builds `pysqlite3==0.6.2` from [`project/`](../project) against SQLite 3.54.1 from the
Bazel Central Registry, using [rules_pycross](https://github.com/jvolkman/rules_pycross) 2.3.0 and
rules_python 2.5.1 (toolchain and `py_test`), on Bazel 9.3.2 and Python 3.14. See
[`native_cc_deps/README.md`](../README.md) for the scenario overview.

## Setup

rules_pycross builds sdists hermetically in sandboxed Bazel build actions (`PycrossPep517Build`)
using Bazel's C/C++ toolchain, then repairs the resulting wheel (`PycrossRepairWheel`). Passing
`native_deps = ["@sqlite3"]` on `setuptools.override` extracts `@sqlite3`'s `CcInfo`: its include
paths are added to `CFLAGS`, and its static and shared libraries are staged in a private
`cc_layer/lib` directory prepended to `LDFLAGS` via `-L`.

Because `-L<cc_layer/lib>` comes before system library paths, `pysqlite3`'s `setup.py` passing
`-lsqlite3` resolves directly against `@sqlite3` with no patch to `setup.py`. On Linux, the linker
selects `@sqlite3`'s `libsqlite3.so` from `cc_layer/lib`, and `repairwheel` automatically bundles it
inside the wheel (`pysqlite3.libs/libsqlite3-*.so`, with `RPATH=$ORIGIN/../pysqlite3.libs`).

As in [`sdists/rules_pycross/`](../../sdists/rules_pycross/README.md), the PEP 517 build backend
(`setuptools`, `wheel`) is pinned in a separate [`build_tools/uv.lock`](build_tools/uv.lock) so the
shared [`project/uv.lock`](../project/uv.lock) stays untouched.

[`MODULE.bazel`](MODULE.bazel) (trimmed):

```starlark
bazel_dep(name = "rules_pycross", version = "2.3.0")
bazel_dep(name = "rules_python", version = "2.5.1")
bazel_dep(name = "sqlite3", version = "3.54.1")

python = use_extension("@rules_python//python/extensions:python.bzl", "python")
python.toolchain(is_default = True, python_version = "3.14")

pycross = use_extension("@rules_pycross//pycross/extensions:pycross.bzl", "pycross")
pycross.configure_toolchains(glibc_version = "2.34")

uv = use_extension("@rules_pycross//pycross/extensions:uv.bzl", "uv")

uv.workspace(name = "build_tools", lock_file = "//build_tools:uv.lock")
uv.repo(name = "build_tools", workspace = "build_tools")

uv.workspace(name = "pypi", lock_file = "//:project/uv.lock")
uv.repo(name = "pypi", workspace = "pypi")
uv.package(
    name = "pysqlite3",
    build_mode = "always",
    build_tools_repo = "build_tools",
    workspace = "pypi",
)

setuptools = use_extension("@rules_pycross//pycross/backends:setuptools.bzl", "setuptools")
setuptools.override(
    name = "pysqlite3",
    native_deps = ["@sqlite3"],
    workspace = "pypi",
)

use_repo(uv, "build_tools", "pypi")
```

[`BUILD.bazel`](BUILD.bazel):

```starlark
py_test(
    name = "sqlite_test",
    srcs = ["project/src/check_sqlite.py"],
    args = ["3.54.1"],
    main = "project/src/check_sqlite.py",
    deps = ["@pypi//pysqlite3"],
)
```

Run:

```sh
bazel test //...
bazel build //naive:sqlite_test   # reproduces missing sqlite3.h error
```

## Result

| Command | Target | Status | Observed |
| --- | --- | --- | --- |
| `bazel test //...` | `//:sqlite_test` | pass | `pysqlite3 _sqlite3.cpython-314-x86_64-linux-gnu.so linked SQLite 3.54.1` (repaired as `manylinux_2_34_x86_64`) |
| `bazel build //naive:sqlite_test` | `//naive:sqlite_test` | build error | `src/blob.h:4:10: fatal error: sqlite3.h: No such file or directory` |

`readelf -d` on the installed `_sqlite3.cpython-314-x86_64-linux-gnu.so` shows only the
wheel-bundled SQLite copy and `libc.so.6` (no host `libsqlite3.so`):

```text
(RPATH)  Library rpath: [$ORIGIN/../pysqlite3.libs]
(NEEDED) Shared library: [libsqlite3-b26f4fd4.so]
(NEEDED) Shared library: [libc.so.6]
```

## What happens with the naive approach

Without `native_deps = ["@sqlite3"]` (reproduced by [`naive/BUILD.bazel`](naive/BUILD.bazel),
tagged `manual`), the sandboxed build cannot find `sqlite3.h`:

```text
$ bazel build //naive:sqlite_test
In file included from src/blob.c:1:
src/blob.h:4:10: fatal error: sqlite3.h: No such file or directory
    4 | #include "sqlite3.h"
      |          ^~~~~~~~~~~
```

## Friction and limitations

- **Host C/C++ toolchain and `glibc_version` check.** Like the `rules_py` module, this module
  registers no hermetic C/C++ toolchain, so `rules_cc` autoconfigures host `gcc`. On a host with
  glibc ≥ 2.34, `sqlite3.c` references `GLIBC_2.34` symbols, so `repairwheel` tags the built wheel
  `manylinux_2_34_x86_64`. With rules_pycross's default `glibc_version = "2.28"`, the repair step
  rejects the wheel as incompatible with the target environment until either
  `pycross.configure_toolchains(glibc_version = "2.34")` is configured (as above) or a hermetic
  C/C++ toolchain targeting glibc ≤ 2.28 is registered.
- **`[tool.uv] no-binary-package` is not read.** rules_pycross reads `pyproject.toml` for workspace
  metadata such as `default-groups`, but does not currently honor `[tool.uv] no-binary-package`
  (while `uv.lock` still records PyPI wheels for `pysqlite3`), so forcing an sdist build requires
  `build_mode = "always"` on `uv.package`.
- **Requires locking build backends.** `setuptools` and `wheel` must be locked in a separate
  `build_tools_repo` (as shown here) or a `[dependency-groups]` group in the main lockfile.
- **`@sqlite3` compile options.** As in the `rules_py` module, `SQLITE_ENABLE_*` defines in
  `pysqlite3`'s `setup.py` apply only to its own C files, not to `@sqlite3`'s amalgamation target.
