from unittest import mock

from core.greetings import greet

from .helpers import expected_greeting


def test_greet_renders_the_template_file(visitor: str) -> None:
    assert greet(visitor) == expected_greeting(visitor)


def test_greet_renderer_can_be_patched_by_dotted_path() -> None:
    with mock.patch("core.rendering.template.render", return_value="patched") as render:
        assert greet("Ada") == "patched"
    render.assert_called_once_with("greeting", name="Ada")
