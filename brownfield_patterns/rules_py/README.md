# Dynamic references in brownfield code with rules_py

This module wires the five dynamic references in [`project/`](../project) using rules_py from
`main` (commit `a8f8c47`, via `git_override`) on Bazel 9.3.2 and Python 3.14. See
[`brownfield_patterns/README.md`](../README.md) for the scenario overview.

## Setup

[`.bazelrc`](.bazelrc) selects the dependency group and turns on `lazy_deps`:

```text
common --@rules_py//py:python_version=3.14
common --@pypi//dep_group=brownfield-app
common --experimental_dormant_deps
common --@rules_py//py:enable_lazy_deps
test --test_output=errors
```

Each reference is declared in [`BUILD.bazel`](BUILD.bazel) on the target that makes it:

| Reference | Wiring |
| --- | --- |
| `mock.patch("core.rendering.template.render")` | `lazy_deps = [":template"]` on `:greetings` |
| `INSTALLED_APPS` strings | `lazy_deps = [":apps", "@pypi//whitenoise"]` on `:settings` |
| `templates.json` next to `__file__` | `data = [":templates"]` (a `filegroup`) on `:template` |
| `core/tests/__init__.py` | `:test_support` (with `helpers.py`) in the test's `deps` |
| `pytest_plugins` in `conftest.py` | `conftest.py` in the test's `data`, `:fixtures` in its `deps` |

```starlark
py_library(
    name = "greetings",
    srcs = ["project/src/core/greetings.py"],
    lazy_deps = [":template"],
    deps = [":core"],
)

py_library(
    name = "settings",
    srcs = ["project/src/core/settings.py"],
    lazy_deps = [
        ":apps",
        "@pypi//whitenoise",
    ],
    deps = [":core"],
)

py_pytest_test(
    name = "core_test",
    srcs = [
        "project/src/core/tests/test_greetings.py",
        "project/src/core/tests/test_registry.py",
    ],
    data = ["project/src/core/tests/conftest.py"],
    deps = [
        ":fixtures",
        ":greetings",
        ":registry",
        ":test_support",
        "@pypi//pytest",
    ],
)
```

`lazy_deps` are materialized only in the executables that depend on the library, so a string
reference that would close a cycle stays out of the build graph, as in
[`first_party_cycles/`](../../first_party_cycles/rules_py/README.md).

Run:

```sh
bazel test //...
bazel build --@rules_py//py:type_check //...
bazel test --@rules_py//py:experimental_indexed_imports=true //...
```

## Result

| Command | Target | Status | Observed |
| --- | --- | --- | --- |
| `bazel test //...` | `//:core_test` | pass | `3 passed` |
| `bazel build --@rules_py//py:type_check //...` | all | pass | `:greetings` and `:settings` are skipped because they have `lazy_deps` |
| `bazel test --@rules_py//py:experimental_indexed_imports=true //...` | `//:core_test` | pass | `3 passed` |

All three commands pass on macOS arm64 and on Linux aarch64 (Debian).

## What happens with the naive approaches

[`naive/BUILD.bazel`](naive/BUILD.bazel) has one `manual` test per reference, each missing only
that wiring:

| Target | Missing | Failure |
| --- | --- | --- |
| `//naive:patch_without_lazy_deps_test` | `lazy_deps` on `:greetings` | `AttributeError: module 'core' has no attribute 'rendering'` |
| `//naive:installed_apps_without_lazy_deps_test` | `lazy_deps` on `:settings` | `ModuleNotFoundError: No module named 'core.apps'` |
| `//naive:template_without_data_test` | `data` on `:template` | `FileNotFoundError: [Errno 2] No such file or directory: '.../core/rendering/templates.json'` |
| `//naive:tests_without_init_test` | `core/tests/__init__.py` | `ImportError: attempted relative import with no known parent package` |
| `//naive:conftest_without_plugin_test` | `:fixtures` in `deps` | `Error importing plugin "core.testing.fixtures": No module named 'core.testing'` |

## Friction and limitations

- Nothing finds these references for you. They are declared by hand, and a missing one fails
  only when the code path runs.
- A `py_library` with `lazy_deps` is not type checked on its own.
- `lazy_deps` must list the transitive closure of what the string references load.
- `py_pytest_test` takes `conftest.py` in `data`, not `srcs`, because every file in `srcs` is
  collected as a test module.
