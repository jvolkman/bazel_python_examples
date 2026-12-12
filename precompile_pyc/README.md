# Precompiled bytecode (`greeter`)

Python compiles each module to bytecode on first import and caches it in `__pycache__/`. In Bazel
runfiles and container images that directory is read-only, so a program without precompiled
bytecode recompiles every module on every start. [`project/`](project) is a small `greeter`
package and an `app.py` entry point.

Each Bazel module checks three things:

- [`project/src/check_pyc_output_group.py`](project/src/check_pyc_output_group.py): a library's
  bytecode can be requested on its own, for the running interpreter.
- [`project/src/check_pycache.py`](project/src/check_pycache.py): before `greeter.messages` is
  imported, its `__pycache__/messages.<cache tag>.pyc` already exists beside the source and is a
  valid hash-based cache of it, so the import loads it instead of compiling.
- [`project/src/check_image_layer.py`](project/src/check_image_layer.py): the image layers of the
  app carry `__pycache__/messages.<cache tag>.pyc` beside `greeter/messages.py`.

## Modules

- [`rules_py/`](rules_py/README.md) (rules_py `main`)
