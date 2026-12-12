import sys
from importlib.machinery import EXTENSION_SUFFIXES

from pysqlite3 import _sqlite3, dbapi2

expected_version = sys.argv[1]
assert _sqlite3.__file__.endswith(tuple(EXTENSION_SUFFIXES)), _sqlite3.__file__
assert dbapi2.sqlite_version == expected_version, (
    f"linked SQLite {dbapi2.sqlite_version}, expected {expected_version}"
)

connection = dbapi2.connect(":memory:")
row = connection.execute(
    "select sqlite_version(), json_extract('{\"a\": 42}', '$.a')"
).fetchone()
assert row == (expected_version, 42), row
print(
    f"pysqlite3 {_sqlite3.__file__.rsplit('/', 1)[-1]} linked SQLite {dbapi2.sqlite_version}"
)
