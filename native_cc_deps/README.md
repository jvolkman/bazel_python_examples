# Linking an sdist against a Bazel `cc_library` (`pysqlite3` and SQLite)

Some C extensions link against a system library. [`project/`](project) locks `pysqlite3==0.6.2`,
whose `setup.py` compiles the `pysqlite3._sqlite3` extension against `sqlite3.h` and links it with
`-lsqlite3` unless the SQLite amalgamation is placed next to it. `[tool.uv] no-binary-package`
forces the sdist build even though PyPI also ships wheels.

The goal is to build it against SQLite from a Bazel `cc_library` (the `sqlite3` module from the
Bazel Central Registry) in a Bazel action, instead of whatever SQLite the host has.
[`project/src/check_sqlite.py`](project/src/check_sqlite.py) imports the compiled extension and
checks the SQLite version it runs against, which is passed by the test.

## Comparison

| | rules_python | [rules_pycross](rules_pycross/README.md) | [rules_py](rules_py/README.md) |
| --- | --- | --- | --- |
| Links sdist against a Bazel `cc_library` | Not supported (`pip.parse` compiles sdists during repository fetch, before Bazel builds `cc_library` targets) | Yes (`setuptools.override(native_deps = ["@sqlite3"])`; also supported on `cmake`, `meson`, and `maturin` backends) | Yes (`uv.override_package(cc_deps = ["@sqlite3"])`; setuptools backend only) |
| Patch to `setup.py` needed | — | No (`cc_layer/lib` is prepended to `LDFLAGS` via `-L`, so `-lsqlite3` resolves against `@sqlite3` directly) | Yes (`pre_build_patches` removes `libraries=["sqlite3"]` so `-lsqlite3` does not link host SQLite) |
| How `@sqlite3` is linked | — | Dynamically linked to `@sqlite3`'s `libsqlite3.so` and bundled into the repaired wheel (`pysqlite3.libs/libsqlite3-*.so`, `RPATH=$ORIGIN/../pysqlite3.libs`) | Statically linked from `@sqlite3`'s archive into `_sqlite3*.so` (no separate `libsqlite3.so`) |
| Reads `[tool.uv] no-binary-package` | — | No (requires `uv.package(name = "pysqlite3", build_mode = "always")`) | Yes (from `pyproject.toml`) |
| Uses shared `project/uv.lock` as-is | — | Yes (with a separate `build_tools/uv.lock` for `setuptools` and `wheel`) | No (`bazel_project/` copies `pyproject.toml`, adds `build`/`setuptools`/`wheel`, and relocks) |
| Host glibc ABI check (without hermetic CC toolchain) | — | `repairwheel` checks ELF symbol versions against `glibc_version` (default `2.28`), requiring `pycross.configure_toolchains(glibc_version = "2.34")` when built with host `gcc` on glibc ≥ 2.34 | Not checked (wheel links against host glibc silently) |

## Modules

- [`rules_pycross/`](rules_pycross/README.md) (rules_pycross 2.3.0)
- [`rules_py/`](rules_py/README.md) (rules_py `main`)
