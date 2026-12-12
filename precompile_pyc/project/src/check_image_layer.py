import sys
import tarfile

members = set()
for path in sys.argv[1:]:
    with tarfile.open(path) as tar:
        members.update(name.removeprefix("./") for name in tar.getnames())

tag = sys.implementation.cache_tag
sources = sorted(name for name in members if name.endswith("/greeter/messages.py"))
assert sources, "greeter/messages.py is not in the image"
for source in sources:
    directory, _, filename = source.rpartition("/")
    bytecode = f"{directory}/__pycache__/{filename[:-3]}.{tag}.pyc"
    assert bytecode in members, f"{bytecode} is not in the image"
    print(source)
    print(bytecode)
