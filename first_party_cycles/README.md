# First-party import cycles (`shop`)

Brownfield Python code often has import cycles between its own modules that Python tolerates at
runtime but a fine-grained Bazel graph does not. [`project/`](project) is a small `shop` package
with two kinds of cycles:

- `customers.py` imports `Order` from `orders.py` under `if TYPE_CHECKING:`, while `orders.py`
  imports `Customer` from `customers.py` at module level.
- `orders.py` imports `pricing` and `invoices` inside function bodies, while `invoices.py` imports
  `Order` from `orders.py` at module level.

The goal is one `py_library` per `.py` file without changing the Python code.
[`project/tests/test_shop.py`](project/tests/test_shop.py) builds an order and renders its invoice,
which runs every deferred import.

## Modules

- [`rules_py/`](rules_py/README.md) (rules_py `main`)
