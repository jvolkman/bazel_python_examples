# Dynamic references in brownfield code (`core`)

Brownfield Python code refers to modules and files in ways a static import scan does not see.
[`project/`](project) is a small `core` package with five of them, each exercised by
[`project/src/core/tests/`](project/src/core/tests):

1. `mock.patch("core.rendering.template.render")` patches a module by dotted path. `greetings.py`
   imports `core.rendering.template` only inside a function, so nothing else loads it.
2. `settings.py` lists `INSTALLED_APPS` as strings (two first-party modules and the `whitenoise`
   distribution), and `registry.py` loads them with `importlib.import_module`.
3. `rendering/template.py` reads `templates.json` from `os.path.dirname(__file__)`.
4. `tests/test_greetings.py` imports `.helpers`, which needs `core/tests/__init__.py` so the test
   module belongs to the `core.tests` package.
5. `tests/conftest.py` sets `pytest_plugins = ["core.testing.fixtures"]`, which provides the
   `visitor` fixture.

## Modules

- [`rules_py/`](rules_py/README.md) (rules_py `main`)
