# Precompiled bytecode with rules_python 2.5.1

This module precompiles the `greeter` package in [`project/`](../project) using
[rules_python](https://github.com/bazel-contrib/rules_python) 2.5.1 (with `rules_pkg` 1.4.0 for the
image tarball) on Bazel 9.3.2 and Python 3.14. See [`precompile_pyc/README.md`](../README.md) for
the scenario overview.

## Setup

By default (`precompile = "inherit"`), a `rules_python` `py_library` declares lazy `PyCompile`
actions (executed via a persistent Bazel worker) that write checked-hash bytecode to
`__pycache__/<stem>.<cache tag>.pyc` beside each source file and attach them to
`PyInfo.transitive_implicit_pyc_files`. Those actions only run when a consumer requests them:

- **In executables and tests:** set `pyc_collection = "include_pyc"` on `py_binary` / `py_test` (or
  globally via `--@rules_python//python/config_settings:pyc_collection=include_pyc`). Alternatively,
  setting `precompile = "enabled"` on a `py_library` (or
  `--@rules_python//python/config_settings:precompile=force_enabled`) makes its `.pyc` files
  required outputs for every consumer.
- **Standalone `.pyc` outputs:** `rules_python` does not expose a `pyc`-only `output_group` on
  `py_library` (`OutputGroupInfo` exposes only `compilation_outputs`), so
  [`pyc_files.bzl`](pyc_files.bzl) reads `PyInfo.transitive_pyc_files` and
  `PyInfo.transitive_implicit_pyc_files` in a small Starlark rule.
- **Container image layers:** `rules_python` does not include a built-in `py_image_layer` rule, so
  `:app_layer` packages `:app` and its runfiles into a tarball with `rules_pkg`'s `pkg_tar`.

[`BUILD.bazel`](BUILD.bazel) (trimmed):

```starlark
py_library(
    name = "greeter",
    srcs = [
        "project/src/greeter/__init__.py",
        "project/src/greeter/messages.py",
    ],
    imports = ["project/src"],
)

pyc_files(
    name = "greeter_pyc",
    deps = [":greeter"],
)

py_test(
    name = "pycache_test",
    srcs = ["project/src/check_pycache.py"],
    main = "project/src/check_pycache.py",
    pyc_collection = "include_pyc",
    deps = [":greeter"],
)

py_binary(
    name = "app",
    srcs = ["project/src/app.py"],
    main = "project/src/app.py",
    pyc_collection = "include_pyc",
    deps = [":greeter"],
)

pkg_tar(
    name = "app_layer",
    srcs = [":app"],
    include_runfiles = True,
)
```

`//:pyc_output_group_test` reads `:greeter_pyc` and `//:image_layer_test` reads `:app_layer`.

Run:

```sh
bazel test //...
bazel test //:naive_pycache_test   # reproduces missing bytecode without pyc_collection
```

## Result

| Command | Target | Status | Observed |
| --- | --- | --- | --- |
| `bazel test //...` | `//:pyc_output_group_test` | pass | `project/src/greeter/__pycache__/__init__.cpython-314.pyc` and `project/src/greeter/__pycache__/messages.cpython-314.pyc` |
| `bazel test //...` | `//:pycache_test` | pass | `loaded greeter.messages from greeter/__pycache__/messages.cpython-314.pyc` |
| `bazel test //...` | `//:image_layer_test` | pass | `app.runfiles/_main/project/src/greeter/__pycache__/messages.cpython-314.pyc` in `app_layer.tar` |
| `bazel test //:naive_pycache_test` | `//:naive_pycache_test` | test failure | `AssertionError: no precompiled bytecode at .../greeter/__pycache__/messages.cpython-314.pyc` |

## What happens with the naive approach

`//:naive_pycache_test` runs `check_pycache.py` with default attributes (`pyc_collection = "inherit"`
and `precompile = "inherit"` on `:greeter`, tagged `manual`). Because `pyc_collection` defaults to
disabled, the implicit `.pyc` files are not included in runfiles:

```text
$ bazel test //:naive_pycache_test
AssertionError: no precompiled bytecode at .../naive_pycache_test.runfiles/_main/project/src/greeter/__pycache__/messages.cpython-314.pyc
```

## Friction and limitations

- **No built-in `pyc` output group.** Requesting only a library's `.pyc` files requires a small
  Starlark rule reading `PyInfo.transitive_implicit_pyc_files` / `PyInfo.transitive_pyc_files`
  (setting `precompile = "enabled"` puts `.pyc` files into `DefaultInfo.files`, but mixed with the
  `.py` sources unless `precompile_source_retention = "omit_source"` is also set).
- **No built-in `py_image_layer` rule.** Building split container layers requires pairing
  `py_binary` with `rules_pkg` (as shown here) or `tar.bzl` and `rules_oci`.
- **Additional precompilation controls.** Unlike `rules_py`, `rules_python` also supports
  `precompile_source_retention = "omit_source"` (bytecode-only runfiles),
  `precompile_invalidation_mode` (`checked_hash` by default, `unchecked_hash` under `-c opt`), and
  `precompile_optimize_level` (`0`, `1`, `2`). Third-party wheels are precompiled via
  `--@rules_python//python/config_settings:precompile` (which `rules_pycross` also honors via its
  per-package `precompile = "auto"` default).
