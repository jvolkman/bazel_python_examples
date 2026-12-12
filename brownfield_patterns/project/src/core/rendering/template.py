import json
import os

TEMPLATES_PATH = os.path.join(os.path.dirname(__file__), "templates.json")


def render(template_name: str, **context: str) -> str:
    with open(TEMPLATES_PATH, encoding="utf-8") as templates_file:
        templates = json.load(templates_file)
    return templates[template_name].format(**context)
