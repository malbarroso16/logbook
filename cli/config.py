import json
from pathlib import Path
from platformdirs import user_config_dir

CONFIG_DIR = Path(user_config_dir("logbook"))
CONFIG_FILE = CONFIG_DIR / "config.json"


def load_config() -> dict:
    if CONFIG_FILE.exists():
        return json.loads(CONFIG_FILE.read_text())
    return {}


def save_config(data: dict) -> None:
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    CONFIG_FILE.write_text(json.dumps(data, indent=2))


def clear_config() -> None:
    if CONFIG_FILE.exists():
        CONFIG_FILE.unlink()


def get_token() -> str | None:
    return load_config().get("access")


def get_base_url() -> str:
    return load_config().get("base_url", "http://localhost:8000/api/v1")
