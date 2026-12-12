# First-party import cycles (`shop`)

Brownfield Python code often has import cycles between its own modules that Python tolerates at
runtime but a fine-grained Bazel graph does not. [`project/`](project) is a small `shop` package
with two kinds of cycles:

- `customers.py` imports `Order` from `orders.py` under `if TYPE_CHECKING:`, while `orders.py`
  imports `Customer` from `customers.py` at module level.
- `orders.py` imports `pricing` and `invoices` inside function bodies, while `invoices.py` imports
  `Order` from `orders.py` at module level.

The goal is to build and test the package without changing the Python code, ideally keeping
fine-grained `py_library` targets. [`project/tests/test_shop.py`](project/tests/test_shop.py)
builds an order and renders its invoice, which runs every deferred import.

`rules_pycross` uses `rules_python`'s `py_library` and `py_test` for first-party code, so its
behavior here is identical to `rules_python`.

## Comparison

| | [rules_python](rules_python/README.md) | [rules_py](rules_py/README.md) |
| --- | --- | --- |
| One `py_library` per file across cycles | Not supported (Bazel rejects cycles in `deps`) | Yes, via `lazy_deps` (backed by Bazel dormant deps) |
| Working setup (no Python changes) | Merge cyclic files (`customers.py`, `orders.py`, `invoices.py`) into one `py_library`; keep acyclic files (`catalog`, `pricing`) per-file | Keep one `py_library` per file; move cycle back edges into `lazy_deps` (flattened to their transitive closure) |
| Experimental flags required | None | `--experimental_dormant_deps` and `--@rules_py//py:enable_lazy_deps` |
| Static analysis / type checking | All targets stay visible to each other inside the merged `py_library` | Targets with `lazy_deps` (`customers`, `orders`) are skipped by `--@rules_py//py:type_check` (`ty`) |
| Runtime footprint of `TYPE_CHECKING` edges | Consumers of `Customer` pull in the whole merged `:orders_cycle` target | `TYPE_CHECKING` imports also go in `lazy_deps`, so `:orders` is still materialized at runtime for consumers of `:customers` |

## Modules

- [`rules_python/`](rules_python/README.md) (rules_python 2.5.1)
- [`rules_py/`](rules_py/README.md) (rules_py `main`)
