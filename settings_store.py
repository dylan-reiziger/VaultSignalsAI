from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

from config import LOCAL_DATA_DIRECTORY


LOGGER = logging.getLogger("vaultsignals.settings")
SETTINGS_PATH = LOCAL_DATA_DIRECTORY / "settings.json"
SCENARIO_HISTORY_PATH = LOCAL_DATA_DIRECTORY / "scenario-history.json"


def load_settings(path: Path, defaults: dict[str, Any]) -> dict[str, Any]:
    result = dict(defaults)
    try:
        saved = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return result
    except (OSError, json.JSONDecodeError) as exc:
        LOGGER.warning("Could not read local settings (%s); defaults will be used.", type(exc).__name__)
        return result

    if not isinstance(saved, dict):
        LOGGER.warning("Local settings are not an object; defaults will be used.")
        return result
    result.update({key: value for key, value in saved.items() if key in defaults})
    return result


def save_settings(path: Path, settings: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = path.with_suffix(path.suffix + ".tmp")
    try:
        temporary_path.write_text(json.dumps(settings, indent=2), encoding="utf-8")
        temporary_path.replace(path)
    except OSError:
        temporary_path.unlink(missing_ok=True)
        raise


def load_json_cache(path: Path) -> object | None:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None
    except (OSError, json.JSONDecodeError) as exc:
        LOGGER.warning("Ignoring invalid local cache file (%s).", type(exc).__name__)
        return None


def save_json_cache(path: Path, payload: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = path.with_suffix(path.suffix + ".tmp")
    try:
        temporary_path.write_text(json.dumps(payload, separators=(",", ":")), encoding="utf-8")
        temporary_path.replace(path)
    except OSError as exc:
        temporary_path.unlink(missing_ok=True)
        LOGGER.warning("Could not update local cache (%s).", type(exc).__name__)
