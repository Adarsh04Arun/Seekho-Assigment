"""Every instruction sent to the AI models, one file each. README.md in this folder lists them."""
import json
from pathlib import Path

FOLDER = Path(__file__).parent


def load(name: str, **values: str) -> str:
    """Read a prompt and fill in its {placeholders}."""
    text = (FOLDER / f"{name}.md").read_text(encoding="utf-8").strip()
    for key, value in values.items():
        text = text.replace("{" + key + "}", value)
    return text


def load_json(name: str) -> dict[str, str]:
    return json.loads((FOLDER / f"{name}.json").read_text(encoding="utf-8"))
