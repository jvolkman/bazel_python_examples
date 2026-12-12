# First-party import cycles with rules_python 2.5.1

This module builds and tests the `shop` package in [`project/`](../project) using
[rules_python](https://github.com/bazel-contrib/rules_python) 2.5.1 on Bazel 9.3.2 and Python 3.14.
See [`first_party_cycles/README.md`](../README.md) for the scenario overview.

## Setup

`rules_python`'s `py_library` has no dormant/lazy dependency mechanism, so `py_library` targets
must form a strict Bazel DAG. Without changing the Python code, files that participate in an import
cycle (`customers.py` ↔ `orders.py` ↔ `invoices.py`) are grouped into a single `py_library` target
(`:orders_cycle`), while acyclic files (`catalog.py`, `pricing.py`) stay as per-file targets.

[`BUILD.bazel`](BUILD.bazel):

```starlark
py_library(
    name = "shop",
    srcs = ["project/src/shop/__init__.py"],
    imports = ["project/src"],
)

py_library(
    name = "catalog",
    srcs = ["project/src/shop/catalog.py"],
    deps = [":shop"],
)

py_library(
    name = "pricing",
    srcs = ["project/src/shop/pricing.py"],
    deps = [":catalog"],
)

py_library(
    name = "orders_cycle",
    srcs = [
        "project/src/shop/customers.py",
        "project/src/shop/invoices.py",
        "project/src/shop/orders.py",
    ],
    deps = [
        ":catalog",
        ":pricing",
        ":shop",
    ],
)

py_test(
    name = "shop_test",
    srcs = ["project/tests/test_shop.py"],
    main = "project/tests/test_shop.py",
    deps = [
        ":catalog",
        ":orders_cycle",
    ],
)
```

No experimental Bazel flags are required.

Run:

```sh
bazel test //...
bazel build //naive:shop_test   # reproduces Bazel dependency cycle with one target per file
```

## Result

| Command | Target | Status | Observed |
| --- | --- | --- | --- |
| `bazel test //...` | `//:shop_test` | pass | Deferred imports of `shop.pricing` and `shop.invoices` resolve at runtime |
| `bazel build //naive:shop_test` | `//naive:shop_test` | analysis error | `cycle in dependency graph: //naive:orders -> //naive:invoices -> //naive:orders` |

## What happens with the naive approach

[`naive/BUILD.bazel`](naive/BUILD.bazel) declares one `py_library` per `.py` file (tagged
`manual`). Bazel rejects the cycle during analysis:

```text
$ bazel build //naive:shop_test
ERROR: .../naive/BUILD.bazel:27:11: in py_library rule //naive:orders: cycle in dependency graph:
    //naive:shop_test
    //naive:orders
.-> //naive:orders
|   //naive:invoices
`-- //naive:orders
```

## Friction and limitations

- **Cannot keep one `py_library` per file across a cycle.** Every strongly connected component of
  mutually importing files must be merged into one `py_library` (or the Python code must be
  refactored to break the cycle).
- **Coarser invalidation inside the cycle.** Editing any file in `:orders_cycle` invalidates
  dependents of all three files (`customers.py`, `orders.py`, `invoices.py`), and any consumer of
  `Customer` also pulls in `orders.py` and `invoices.py`.
- **Works with standard Bazel semantics.** No experimental flags (`--experimental_dormant_deps`) are
  needed, all three files remain visible to each other for static analysis and type checkers without
  skipping cyclic targets, and transitive dependencies do not need to be flattened by hand.
