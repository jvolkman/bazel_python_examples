import importlib.util
import pathlib
import sys

tag = sys.implementation.cache_tag
expected = {
    f"greeter/__pycache__/__init__.{tag}.pyc",
    f"greeter/__pycache__/messages.{tag}.pyc",
}
paths = [pathlib.Path(arg) for arg in sys.argv[1:]]
found = {path.relative_to(path.parents[2]).as_posix() for path in paths}
assert found == expected, f"pyc output group holds {sorted(found)}"
for path in paths:
    assert path.read_bytes()[:4] == importlib.util.MAGIC_NUMBER, path
    print(path)
