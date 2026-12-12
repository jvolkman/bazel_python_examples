# First-party import cycles with rules_py

This module splits the `shop` package in [`project/`](../project) into one `py_library` per file
using rules_py from `main` (commit `a8f8c47`, via `git_override`) on Bazel 9.3.2 and Python 3.14.
See [`first_party_cycles/README.md`](../README.md) for the scenario overview.

## Setup

With `--experimental_dormant_deps` and `--@rules_py//py:enable_lazy_deps`, a `py_library` can list
imports that must not become build graph edges in `lazy_deps`. They are recorded as Bazel dormant
dependencies and materialized only by the `py_binary` or `py_test` that depends on the library, so
the cycle never reaches the build graph.

[`.bazelrc`](.bazelrc):

```text
common --@rules_py//py:python_version=3.14
common --experimental_dormant_deps
common --@rules_py//py:enable_lazy_deps
test --test_output=errors
```

[`BUILD.bazel`](BUILD.bazel) keeps module-level imports in `deps` and moves the back edges of each
cycle to `lazy_deps`:

```starlark
py_library(
    name = "customers",
    srcs = ["project/src/shop/customers.py"],
    lazy_deps = [":orders"],
    deps = [":shop"],
)

py_library(
    name = "orders",
    srcs = ["project/src/shop/orders.py"],
    lazy_deps = [
        ":invoices",
        ":pricing",
    ],
    deps = [
        ":catalog",
        ":customers",
    ],
)

py_library(
    name = "invoices",
    srcs = ["project/src/shop/invoices.py"],
    deps = [
        ":orders",
        ":pricing",
    ],
)
```

`lazy_deps` must list the transitive closure of a library's deferred imports, because Bazel
materializes only one lazy edge ([bazelbuild/bazel#33229](https://github.com/bazelbuild/bazel/issues/33229)).
An executable that misses part of that closure fails analysis with
`lazy_deps are materialized one edge deep`.

Run:

```sh
bazel test //...
bazel build --@rules_py//py:type_check //...
bazel test --@rules_py//py:experimental_indexed_imports=true //...
```

## Result

| Command | Target | Status | Observed |
| --- | --- | --- | --- |
| `bazel test //...` | `//:shop_test` | pass | Deferred imports of `shop.pricing` and `shop.invoices` resolve at runtime |
| `bazel build --@rules_py//py:type_check //...` | all | pass | `ty` checks `catalog`, `pricing`, `invoices`, and the test; `customers` and `orders` are skipped |
| `bazel test --@rules_py//py:experimental_indexed_imports=true //...` | `//:shop_test` | pass | Same result with indexed imports |

All three commands pass on Linux x86_64, macOS arm64, and Linux aarch64 (Debian).

## What happens with the naive approach

[`naive/BUILD.bazel`](naive/BUILD.bazel) declares the same libraries with every import in `deps`
(tagged `manual`). Analysis fails:

```text
$ bazel build //naive:shop_test
ERROR: .../naive/BUILD.bazel:27:11: in py_lazy_node rule //naive:orders.lazy: cycle in dependency graph:
    //naive:shop_test
    //naive:_shop_test.venv
    //naive:shop_test.lazy
    //naive:orders.lazy
.-> //naive:orders.lazy
|   //naive:invoices.lazy
`-- //naive:orders.lazy
```

Without the two flags the same cycle is reported between `//naive:orders` and `//naive:invoices`.

Removing `:invoices` from the `lazy_deps` of `:orders` builds, and the test fails at runtime with
`ModuleNotFoundError: No module named 'shop.invoices'`.

## Friction and limitations

- A `py_library` with `lazy_deps` is not type checked on its own, because the modules it imports
  only exist once an executable materializes them. Setting `type_check = True` on `:customers` or
  `:orders` fails with `unresolved-import`.
- `TYPE_CHECKING` imports also go in `lazy_deps`, so `:orders` is materialized at runtime for any
  executable that depends on `:customers`, even though `customers.py` never imports it at runtime.
- `lazy_deps` must be flattened by hand to the transitive closure of deferred imports.
- Both flags are experimental.
