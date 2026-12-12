import importlib.util
import pathlib
import sys

spec = importlib.util.find_spec("greeter.messages")
assert spec is not None and spec.origin is not None and spec.cached is not None
cached = pathlib.Path(spec.cached)
assert cached.is_file(), f"no precompiled bytecode at {cached}"
assert cached.parent.name == "__pycache__", cached
assert cached.parent.parent == pathlib.Path(spec.origin).parent, cached

header = cached.read_bytes()[:16]
assert header[:4] == importlib.util.MAGIC_NUMBER, "bytecode is for another interpreter"
assert int.from_bytes(header[4:8], "little") & 1, "bytecode is not hash-based"
source = pathlib.Path(spec.origin).read_bytes()
assert header[8:16] == importlib.util.source_hash(source), (
    "bytecode does not match its source"
)

sys.dont_write_bytecode = True
from greeter.messages import greeting

assert greeting("pyc") == "Hello, pyc!"
print(f"loaded {spec.name} from {cached.relative_to(cached.parents[2])}")
