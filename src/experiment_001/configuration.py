"""Load, validate, and save experiment configuration profiles.

The configuration layer is deliberately dependency-free. The GUI can read
configs/settings_schema.json to render controls without hard-coding settings.
"""
from __future__ import annotations

import copy
import json
import re
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[2]
CONFIG_DIR = PROJECT_ROOT / "configs"
SCHEMA_PATH = CONFIG_DIR / "settings_schema.json"
BASELINE_PATH = CONFIG_DIR / "baseline_001.json"
PROFILE_DIR = CONFIG_DIR / "profiles"


class ConfigurationError(ValueError):
    """Raised when a configuration cannot be loaded or validated."""


def _read_json(path: Path) -> dict[str, Any]:
    try:
        with path.open("r", encoding="utf-8") as handle:
            value = json.load(handle)
    except FileNotFoundError as exc:
        raise ConfigurationError(f"Configuration file not found: {path.name}") from exc
    except json.JSONDecodeError as exc:
        raise ConfigurationError(f"Invalid JSON in {path.name}: {exc}") from exc
    if not isinstance(value, dict):
        raise ConfigurationError(f"{path.name} must contain a JSON object.")
    return value


def _get_path(data: dict[str, Any], dotted_path: str) -> Any:
    current: Any = data
    for part in dotted_path.split("."):
        if not isinstance(current, dict) or part not in current:
            raise ConfigurationError(f"Missing required setting: {dotted_path}")
        current = current[part]
    return current


def _set_path(data: dict[str, Any], dotted_path: str, value: Any) -> None:
    parts = dotted_path.split(".")
    current = data
    for part in parts[:-1]:
        current = current[part]
    current[parts[-1]] = value


def load_schema() -> dict[str, Any]:
    """Return the setting definitions used by configuration editors."""
    return _read_json(SCHEMA_PATH)


def validate_configuration(config: dict[str, Any]) -> list[str]:
    """Return validation errors; an empty list means the profile is valid."""
    errors: list[str] = []
    if not isinstance(config, dict):
        return ["Configuration must be a JSON object."]

    try:
        schema = load_schema()
    except ConfigurationError as exc:
        return [str(exc)]

    for category in schema.get("categories", []):
        for setting in category.get("settings", []):
            path = setting["path"]
            try:
                value = _get_path(config, path)
            except ConfigurationError as exc:
                errors.append(str(exc))
                continue

            kind = setting["type"]
            valid_type = {
                "boolean": lambda v: isinstance(v, bool),
                "integer": lambda v: isinstance(v, int) and not isinstance(v, bool),
                "number": lambda v: isinstance(v, (int, float)) and not isinstance(v, bool),
                "choice": lambda v: isinstance(v, str),
            }.get(kind, lambda _v: False)(value)
            if not valid_type:
                errors.append(f"{path} must be of type {kind}.")
                continue

            if "min" in setting and value < setting["min"]:
                errors.append(f"{path} must be at least {setting['min']}.")
            if "max" in setting and value > setting["max"]:
                errors.append(f"{path} must be no more than {setting['max']}.")
            if kind == "choice" and value not in setting.get("options", []):
                errors.append(f"{path} must be one of: {', '.join(setting['options'])}.")

    # Cross-setting constraints that cannot be expressed by a single field.
    try:
        env = config["environment"]
        terrain = env["terrain"]
        if terrain["elevation_scale_min_tiles"] > terrain["elevation_scale_max_tiles"]:
            errors.append("Elevation scale minimum cannot exceed its maximum.")
        if terrain["moisture_scale_min_tiles"] > terrain["moisture_scale_max_tiles"]:
            errors.append("Moisture scale minimum cannot exceed its maximum.")
        if env["maximum_ticks_per_episode"] != env["ticks_per_day"] * env["maximum_days"]:
            errors.append("maximum_ticks_per_episode must equal ticks_per_day × maximum_days.")

        resources = env["resources"]
        for resource, distribution in resources["cluster_probabilities"].items():
            total = sum(distribution.values())
            if any(not 0 <= probability <= 1 for probability in distribution.values()):
                errors.append(f"Cluster probabilities for {resource} must be between 0 and 1.")
            if abs(total - 1.0) > 1e-9:
                errors.append(f"Cluster probabilities for {resource} must sum to 1.0.")

        probabilities = resources["base_placement_event_probabilities"]
        for resource, probability in probabilities.items():
            if not 0 <= probability <= 1:
                errors.append(f"Placement probability for {resource} must be between 0 and 1.")
    except (KeyError, TypeError) as exc:
        errors.append(f"Configuration structure is incomplete: {exc}")

    return errors


def load_configuration(profile_id: str = "baseline_001") -> dict[str, Any]:
    """Load a profile by ID. The baseline is read-only through this module."""
    if not re.fullmatch(r"[a-zA-Z0-9_-]{1,64}", profile_id):
        raise ConfigurationError("Profile ID may contain only letters, numbers, '_' and '-'.")
    path = BASELINE_PATH if profile_id == "baseline_001" else PROFILE_DIR / f"{profile_id}.json"
    config = _read_json(path)
    errors = validate_configuration(config)
    if errors:
        raise ConfigurationError("Invalid configuration:\n- " + "\n- ".join(errors))
    return config


def save_profile(config: dict[str, Any], profile_id: str) -> Path:
    """Save a validated copy under configs/profiles; never overwrite baseline."""
    if profile_id == "baseline_001":
        raise ConfigurationError("The baseline profile is protected. Save a copy under a new ID.")
    if not re.fullmatch(r"[a-zA-Z0-9_-]{1,64}", profile_id):
        raise ConfigurationError("Profile ID may contain only letters, numbers, '_' and '-'.")
    errors = validate_configuration(config)
    if errors:
        raise ConfigurationError("Cannot save invalid configuration:\n- " + "\n- ".join(errors))

    PROFILE_DIR.mkdir(parents=True, exist_ok=True)
    destination = PROFILE_DIR / f"{profile_id}.json"
    if destination.exists():
        raise ConfigurationError(f"Profile already exists: {profile_id}. Choose another ID.")
    payload = copy.deepcopy(config)
    payload["configuration_id"] = profile_id
    payload["status"] = "custom"
    with destination.open("x", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=2, ensure_ascii=False)
        handle.write("\n")
    return destination


def duplicate_profile(source_id: str, new_id: str) -> Path:
    """Create a new editable profile from an existing profile."""
    return save_profile(load_configuration(source_id), new_id)


def update_profile(config: dict[str, Any], profile_id: str) -> Path:
    """Update an existing custom profile; the baseline is never writable."""
    if profile_id == "baseline_001":
        raise ConfigurationError("The baseline profile is protected and cannot be overwritten.")
    if not re.fullmatch(r"[a-zA-Z0-9_-]{1,64}", profile_id):
        raise ConfigurationError("Profile ID may contain only letters, numbers, '_' and '-'.")
    errors = validate_configuration(config)
    if errors:
        raise ConfigurationError("Cannot update invalid configuration:\\n- " + "\\n- ".join(errors))

    PROFILE_DIR.mkdir(parents=True, exist_ok=True)
    destination = PROFILE_DIR / f"{profile_id}.json"
    if not destination.is_file():
        raise ConfigurationError(f"Custom profile does not exist: {profile_id}")
    payload = copy.deepcopy(config)
    payload["configuration_id"] = profile_id
    payload["status"] = "custom"
    temporary = destination.with_suffix(".json.tmp")
    with temporary.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=2, ensure_ascii=False)
        handle.write("\\n")
    temporary.replace(destination)
    return destination
