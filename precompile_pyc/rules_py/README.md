# Precompiled bytecode with rules_py

This module precompiles the `greeter` package in [`project/`](../project) using rules_py from
`main` (commit `a8f8c47`, via `git_override`) on Bazel 9.3.2 and Python 3.14. See
[`precompile_pyc/README.md`](../README.md) for the scenario overview.

## Setup

rules_py compiles each first-party `.py` source in its own action to
`__pycache__/<stem>.<cache tag>.pyc` beside the source. Libraries expose it as the `pyc` output
group. Executables ship it in their runfiles with `precompile = "pycache"` (or
`--@rules_py//py:precompile=pycache` for every executable that leaves `precompile` unset), and
`py_image_layer` places it next to the source in the image.

[`BUILD.bazel`](BUILD.bazel):

```starlark
py_library(
    name = "greeter",
    srcs = [
        "project/src/greeter/__init__.py",
        "project/src/greeter/messages.py",
    ],
    imports = ["project/src"],
)

filegroup(
    name = "greeter_pyc",
    srcs = [":greeter"],
    output_group = "pyc",
)

py_test(
    name = "pycache_test",
    srcs = ["project/src/check_pycache.py"],
    main = "project/src/check_pycache.py",
    precompile = "pycache",
    deps = [":greeter"],
)

py_binary(
    name = "app",
    srcs = ["project/src/app.py"],
    main = "project/src/app.py",
    precompile = "pycache",
    deps = [":greeter"],
)

py_image_layer(
    name = "app_layers",
    binaries = [":app"],
)
```

`//:pyc_output_group_test` reads `:greeter_pyc` and `//:image_layer_test` reads `:app_layers`.

Run: `bazel test //...`

## Result

| Command | Target | Status | Observed |
| --- | --- | --- | --- |
| `bazel test //...` | `//:pyc_output_group_test` | pass | `greeter/__pycache__/__init__.cpython-314.pyc` and `greeter/__pycache__/messages.cpython-314.pyc` |
| `bazel test //...` | `//:pycache_test` | pass | `loaded greeter.messages from greeter/__pycache__/messages.cpython-314.pyc` |
| `bazel test //...` | `//:image_layer_test` | pass | `app.runfiles/_main/project/src/greeter/__pycache__/messages.cpython-314.pyc` in `app_layers_default.tar.gz` |

All three tests pass on Linux x86_64, macOS arm64, and Linux aarch64 (Debian).

## What happens with the naive approach

`//:naive_pycache_test` runs the same check without `precompile` (tagged `manual`). The default is
`off`, so the runfiles carry sources only:

```text
$ bazel test //:naive_pycache_test
AssertionError: no precompiled bytecode at .../naive_pycache_test.runfiles/_main/project/src/greeter/__pycache__/messages.cpython-314.pyc
```

With `precompile = "off"` on `:app`, `//:image_layer_test` fails the same way:
`app.runfiles/_main/project/src/greeter/__pycache__/messages.cpython-314.pyc is not in the image`.

## Friction and limitations

- The standard library's bytecode ships with the interpreter only under
  `--@rules_py//py:precompile=pycache`. The `precompile` attribute cannot change the toolchain's
  configuration, so `precompile = "pycache"` alone leaves the standard library uncompiled.
- `precompile` covers first-party sources. Wheels are compiled when rules_py installs them, under a
  separate flag.
- `py_image_layer` takes the interpreter of the target platform. Building these layers on macOS
  packages a macOS interpreter; a Linux image needs a Linux target platform.
