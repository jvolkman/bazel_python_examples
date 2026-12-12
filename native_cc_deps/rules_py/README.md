# Linking an sdist against a Bazel `cc_library` with rules_py

This module builds `pysqlite3==0.6.2` from [`project/`](../project) against SQLite 3.54.1 from the
Bazel Central Registry, using rules_py from `main` (commit `a8f8c47`, via `git_override`) on
Bazel 9.3.2 and Python 3.14. See [`native_cc_deps/README.md`](../README.md) for the scenario
overview.

## Setup

rules_py builds sdists with C extensions in a sandboxed action with the C/C++ toolchain Bazel
resolves.
`uv.override_package(cc_deps = [...])` passes the `CcInfo` of Bazel targets to that build: their
headers and include paths become compile flags, and their static archives are linked into the
extension.

`pysqlite3`'s `setup.py` also passes `-lsqlite3`, which the linker resolves against the host's
SQLite if there is one. [`pysqlite3_cc_deps.patch`](pysqlite3_cc_deps.patch) removes that line with
`pre_build_patches`, so every SQLite symbol comes from the `cc_library`.

[`MODULE.bazel`](MODULE.bazel):

```starlark
bazel_dep(name = "sqlite3", version = "3.54.1")

uv = use_extension("@rules_py//uv:extensions.bzl", "uv")
uv.declare_hub(hub_name = "pypi")
uv.project(
    hub_name = "pypi",
    lock = "//bazel_project:uv.lock",
    pyproject = "//bazel_project:pyproject.toml",
)
uv.override_package(
    name = "pysqlite3",
    cc_deps = ["@sqlite3"],
    pre_build_patches = ["//:pysqlite3_cc_deps.patch"],
)
use_repo(uv, "pypi")
```

As in [`sdists/`](../../sdists/rules_py/README.md), rules_py requires the build frontend and
backend (`build`, `setuptools`, and `wheel`) to be locked in the same `uv.lock`, so
[`bazel_project/pyproject.toml`](bazel_project/pyproject.toml) copies `project/pyproject.toml`,
adds those build dependencies, and relocks [`bazel_project/uv.lock`](bazel_project/uv.lock) while
leaving [`project/`](../project) runtime-only.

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

Run: `bazel test //...`

## Result

| Command | Platform | Target | Status | Observed |
| --- | --- | --- | --- | --- |
| `bazel test //...` | Linux x86_64 | `//:sqlite_test` | pass | `pysqlite3 _sqlite3.cpython-314-x86_64-linux-gnu.so linked SQLite 3.54.1` |
| `bazel test //...` | Linux aarch64 (Debian, no SQLite headers or library installed) | `//:sqlite_test` | pass | `pysqlite3 _sqlite3.cpython-314-aarch64-linux-gnu.so linked SQLite 3.54.1` |
| `bazel test //...` | macOS arm64 | `//:sqlite_test` | pass | `pysqlite3 _sqlite3.cpython-314-darwin.so linked SQLite 3.54.1` |

The extension needs no SQLite shared library: `readelf -d` lists only `libc.so.6` and
`ld-linux-aarch64.so.1`, and `otool -L` on macOS lists no `libsqlite3.dylib`.

## What happens with the naive approaches

1. **No `cc_deps`** ([`naive/`](naive), a separate module excluded by `.bazelignore`): the build
   compiles against whatever `sqlite3.h` the host provides. On Linux without SQLite headers it
   fails:

```text
$ cd naive && bazel test //...
src/blob.h:4:10: fatal error: sqlite3.h: No such file or directory
```

   On macOS it picks up the SDK header, which does not declare the load-extension API:

```text
src/connection.c:1491:10: error: call to undeclared function 'sqlite3_enable_load_extension'; ISO C99 and later do not support implicit function declarations [-Wimplicit-function-declaration]
```

2. **`cc_deps` without the patch**: the archive from `@sqlite3` is on the link line, but so is the
   `-lsqlite3` from `setup.py`. On Linux without the SQLite library the link fails:

```text
/usr/bin/ld: cannot find -lsqlite3: No such file or directory
```

   On macOS the link succeeds and the test passes, but `otool -L` also lists
   `/usr/lib/libsqlite3.dylib`.

## Friction and limitations

- This module registers no C/C++ toolchain, so Bazel uses the one rules_cc autoconfigures from the
  host: Xcode `clang` on macOS, and `gcc` with `/usr/bin/ld` on Linux. SQLite comes from
  `@sqlite3`, but the compiler, linker, and C runtime are the host's unless the module registers a
  hermetic toolchain.
- `cc_deps` adds include paths and archives but cannot remove the `libraries` an sdist's
  `setup.py` hardcodes. A package that links `-l<name>` for the same library needs a patch.
- `cc_deps` works only with the setuptools build backend.
- The `sqlite3` module from the Bazel Central Registry builds the amalgamation with its default
  options. `SQLITE_ENABLE_*` defines in `pysqlite3`'s `setup.py` apply only to its own sources, so
  features such as FTS5 are not available.
- `build`, `setuptools`, and `wheel` must be locked in the same `uv.lock` as the runtime
  dependencies.
