"""Validate a completed market snapshot and write a compact health record."""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from validate_market_data import validate_market_data

SOURCE = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("scanner-data.json")
TARGET = Path("data-health.json")


def main() -> int:
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    summary = validate_market_data(data, max_age_seconds=900)
    valid = [
        item["symbol"] for item in data["assets"]
        if isinstance(item.get("spot"), dict)
        and isinstance(item["spot"].get("close"), (int, float))
        and item["spot"]["close"] > 0
    ]
    missing = [item["symbol"] for item in data["assets"] if item["symbol"] not in valid]
    health = {
        "status": "healthy" if len(valid) == 15 and not data.get("errors") else "degraded",
        "generatedAt": data["generatedAt"],
        "validatedAt": datetime.now(timezone.utc).isoformat(),
        "ageSecondsAtValidation": round(summary["age_seconds"]),
        "expectedAssets": 15,
        "validSpotAssets": len(valid),
        "missingSpotSymbols": missing,
        "scannerErrors": data.get("errors") or [],
        "provider": data.get("provider"),
    }
    TARGET.write_text(json.dumps(health, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(health, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
