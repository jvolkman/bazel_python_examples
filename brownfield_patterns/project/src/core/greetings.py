DEFAULT_NAME = "world"


def greet(name: str | None = None) -> str:
    from core.rendering import template

    return template.render("greeting", name=name or DEFAULT_NAME)
