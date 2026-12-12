import importlib
from types import ModuleType

from core.settings import INSTALLED_APPS


def load_apps() -> dict[str, ModuleType]:
    return {name: importlib.import_module(name) for name in INSTALLED_APPS}
