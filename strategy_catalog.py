"""Validated metadata catalog for independent scanner strategies."""
from __future__ import annotations
import json
from pathlib import Path
from typing import Any

DEFAULT_CATALOG_PATH = Path(__file__).with_name("strategy-catalog.json")
VALID_STATUSES = {"active", "planned"}
VALID_MARKET_MODES = {"SPOT", "FUTURES"}

class StrategyCatalogError(ValueError):
    """Raised when strategy catalog metadata is incomplete or inconsistent."""

def load_strategy_catalog(path: str | Path = DEFAULT_CATALOG_PATH) -> dict[str, Any]:
    """Load and validate the strategy catalog JSON."""
    try:
        catalog = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise StrategyCatalogError(f"Cannot load strategy catalog: {exc}") from exc
    if not isinstance(catalog, dict) or catalog.get("schema_version") != 1:
        raise StrategyCatalogError("Unsupported or missing strategy catalog schema_version")
    strategies = catalog.get("strategies")
    if not isinstance(strategies, list) or not strategies:
        raise StrategyCatalogError("strategies must be a non-empty list")
    by_id: dict[str, dict[str, Any]] = {}
    for item in strategies:
        if not isinstance(item, dict):
            raise StrategyCatalogError("Each strategy entry must be an object")
        strategy_id = item.get("id")
        if not isinstance(strategy_id, str) or not strategy_id.strip():
            raise StrategyCatalogError("Every strategy must have a non-empty id")
        if strategy_id in by_id:
            raise StrategyCatalogError(f"Duplicate strategy id: {strategy_id}")
        if not isinstance(item.get("name"), str) or not item["name"].strip():
            raise StrategyCatalogError(f"Strategy {strategy_id} must have a name")
        status = item.get("status")
        if status not in VALID_STATUSES:
            raise StrategyCatalogError(f"Strategy {strategy_id} has invalid status")
        if not isinstance(item.get("enabled"), bool):
            raise StrategyCatalogError(f"Strategy {strategy_id} must declare enabled as boolean")
        if status != "active" and item["enabled"]:
            raise StrategyCatalogError(f"Planned strategy {strategy_id} cannot be enabled")
        timeframes = item.get("supported_timeframes" if status == "active" else "planned_timeframes")
        modes = item.get("supported_market_modes" if status == "active" else "planned_market_modes")
        if not isinstance(timeframes, list) or any(not isinstance(v, str) or not v for v in timeframes):
            raise StrategyCatalogError(f"Strategy {strategy_id} has invalid timeframe metadata")
        if not isinstance(modes, list) or any(v not in VALID_MARKET_MODES for v in modes):
            raise StrategyCatalogError(f"Strategy {strategy_id} has invalid market-mode metadata")
        if status == "active" and (not timeframes or not modes):
            raise StrategyCatalogError(f"Active strategy {strategy_id} must declare timeframes and market modes")
        if not isinstance(item.get("description"), str) or not item["description"].strip():
            raise StrategyCatalogError(f"Strategy {strategy_id} must have a description")
        by_id[strategy_id] = item
    default_id = catalog.get("default_strategy_id")
    default = by_id.get(default_id)
    if default is None or default.get("status") != "active" or not default.get("enabled"):
        raise StrategyCatalogError("default_strategy_id must reference an enabled active strategy")
    return catalog

def get_strategy_profile(strategy_id: str, catalog: dict[str, Any] | None = None) -> dict[str, Any] | None:
    """Return one strategy profile by id, or None when absent."""
    data = catalog if catalog is not None else load_strategy_catalog()
    return next((item for item in data["strategies"] if item["id"] == strategy_id), None)
