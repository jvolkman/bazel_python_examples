# Linking an sdist against a Bazel `cc_library` (`pysqlite3` and SQLite)

Some C extensions link against a system library. [`project/`](project) locks `pysqlite3==0.6.2`,
whose `setup.py` compiles the `pysqlite3._sqlite3` extension against `sqlite3.h` and links it with
`-lsqlite3` unless the SQLite amalgamation is placed next to it. `[tool.uv] no-binary-package`
forces the sdist build even though PyPI also ships wheels.

The goal is to build it against SQLite from a Bazel `cc_library` (the `sqlite3` module from the
Bazel Central Registry) with Bazel's C/C++ toolchain, instead of whatever SQLite the host has.
[`project/src/check_sqlite.py`](project/src/check_sqlite.py) imports the compiled extension and
checks the SQLite version it runs against, which is passed by the test.

## Modules

- [`rules_py/`](rules_py/README.md) (rules_py `main`)
