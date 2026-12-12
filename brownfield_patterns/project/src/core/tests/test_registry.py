from core.registry import load_apps


def test_installed_apps_are_imported_by_name() -> None:
    apps = load_apps()
    assert apps["core.apps.billing"].LABEL == "billing"
    assert apps["core.apps.reports"].LABEL == "reports"
    assert apps["whitenoise"].__name__ == "whitenoise"
