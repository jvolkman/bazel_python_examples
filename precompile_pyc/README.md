# Precompiled bytecode (`greeter`)

Python compiles each module to bytecode on first import and caches it in `__pycache__/`. In Bazel
runfiles and container images that directory is read-only, so a program without precompiled
bytecode recompiles every module on every start. [`project/`](project) is a small `greeter`
package and an `app.py` entry point (with no third-party dependencies).

Each Bazel module checks three things:

- [`project/src/check_pyc_output_group.py`](project/src/check_pyc_output_group.py): a library's
  bytecode can be requested on its own, for the running interpreter.
- [`project/src/check_pycache.py`](project/src/check_pycache.py): before `greeter.messages` is
  imported, its `__pycache__/messages.<cache tag>.pyc` already exists beside the source and is a
  valid hash-based cache of it, so the import loads it instead of compiling.
- [`project/src/check_image_layer.py`](project/src/check_image_layer.py): the image layers of the
  app carry `__pycache__/messages.<cache tag>.pyc` beside `greeter/messages.py`.

`rules_pycross` uses `rules_python`'s `py_library`, `py_binary`, and `py_test` for first-party code,
so first-party precompilation behaves identically to `rules_python` (for third-party wheels,
`rules_pycross` also honors `--@rules_python//python/config_settings:precompile` via its default
`precompile = "auto"` setting).

## Comparison

| | [rules_python](rules_python/README.md) | [rules_py](rules_py/README.md) |
| --- | --- | --- |
| Enable on binaries / tests | `pyc_collection = "include_pyc"` (or `--@rules_python//python/config_settings:pyc_collection=include_pyc`); or `precompile = "enabled"` on `py_library` | `precompile = "pycache"` (or `--@rules_py//py:precompile=pycache`) |
| Compilation execution | Persistent Bazel worker (`PyCompile`), declared lazily on `py_library` | One Bazel action per `.py` file |
| Requesting only `.pyc` from a `py_library` | No built-in `pyc` output group; read `PyInfo.transitive_implicit_pyc_files` / `transitive_pyc_files` via a small Starlark rule ([`pyc_files.bzl`](rules_python/pyc_files.bzl)) | Built-in `output_group = "pyc"` via `filegroup` |
| Container image layer | No built-in rule; pair `py_binary` with `rules_pkg` (`pkg_tar(include_runfiles = True)`) or `tar.bzl` + `rules_oci` | Built-in `py_image_layer` rule (splits interpreter, third-party, and app layers) |
| Extra precompile knobs | `precompile_source_retention = "omit_source"` (bytecode-only), `precompile_invalidation_mode`, `precompile_optimize_level` | `precompile = "pycache"` or `"off"` (stdlib bytecode requires `--@rules_py//py:precompile=pycache`) |

## Modules

- [`rules_python/`](rules_python/README.md) (rules_python 2.5.1)
- [`rules_py/`](rules_py/README.md) (rules_py `main`)
