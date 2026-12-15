"""Check the actually deployed market snapshot and dispatch a refresh if stale."""
from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from security_utils import redact_secrets

REPO = os.environ.get("GH_REPOSITORY", "aleksej1r1-stack/crypto-market-scanner")
API = os.environ.get("GH_API_URL", "https://api.github.com")
TOKEN = os.environ.get("GH_TOKEN", "")
DATA_URL = os.environ.get(
    "MARKET_DATA_URL",
    "https://aleksej1r1-stack.github.io/crypto-market-scanner/scanner-data.json",
)
WORKFLOW_FILE = "ai_market.yml"
STALE_AFTER_SECONDS = 20 * 60
RETRY_FAILED_AFTER_SECONDS = 10 * 60


def request_json(url: str, *, method: str = "GET", body: dict | None = None) -> dict:
    headers = {
        "Accept": "application/vnd.github+json" if "api.github.com" in url else "application/json",
        "User-Agent": "CryptoScanner-DataWatchdog/1.0",
        "Cache-Control": "no-cache",
    }
    if "api.github.com" in url:
        if not TOKEN:
            raise RuntimeError("GH_TOKEN is required for GitHub API requests")
        headers["Authorization"] = f"Bearer {TOKEN}"
        headers["X-GitHub-Api-Version"] = "2022-11-28"
    payload = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(url, data=payload, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=20) as response:
        raw = response.read()
    return json.loads(raw.decode("utf-8")) if raw else {}


def deployed_age_seconds() -> tuple[float, str]:
    data = request_json(DATA_URL + "?watchdog=" + str(int(datetime.now(timezone.utc).timestamp())))
    stamp = data.get("generatedAt")
    if not isinstance(stamp, str) or not stamp:
        raise RuntimeError("Deployed scanner-data.json has no generatedAt timestamp")
    generated = datetime.fromisoformat(stamp.replace("Z", "+00:00"))
    if generated.tzinfo is None:
        raise RuntimeError("Deployed generatedAt timestamp has no timezone")
    age = (datetime.now(timezone.utc) - generated.astimezone(timezone.utc)).total_seconds()
    if age < -300:
        raise RuntimeError(f"Deployed data timestamp is in the future ({age:.0f}s)")
    return age, stamp


def main() -> int:
    try:
        age, stamp = deployed_age_seconds()
        print(f"Deployed market snapshot: {stamp}; age={age / 60:.1f} minutes.")
    except (OSError, ValueError, RuntimeError, urllib.error.URLError) as exc:
        age = float("inf")
        print(f"Cannot verify deployed market data: {redact_secrets(exc)}", file=sys.stderr)

    if age <= STALE_AFTER_SECONDS:
        print("Deployed market data is fresh; no dispatch required.")
        return 0

    runs_url = f"{API}/repos/{REPO}/actions/workflows/{WORKFLOW_FILE}/runs?branch=main&per_page=20"
    runs = request_json(runs_url).get("workflow_runs", [])
    active = [
        run for run in runs
        if run.get("status") in ("queued", "in_progress")
        and run.get("event") != "pull_request"
    ]
    if active:
        print("A market refresh is already queued or running; avoiding duplicate dispatch.")
        return 0

    recent_failures = [
        run for run in runs
        if run.get("status") == "completed"
        and run.get("conclusion") in ("failure", "timed_out", "cancelled")
        and run.get("event") != "pull_request"
    ]
    if recent_failures:
        failed_at = datetime.fromisoformat(
            recent_failures[0]["updated_at"].replace("Z", "+00:00")
        )
        failure_age = (datetime.now(timezone.utc) - failed_at).total_seconds()
        if failure_age < RETRY_FAILED_AFTER_SECONDS:
            print(f"Previous refresh failed {failure_age / 60:.1f} minutes ago; waiting before retry.")
            return 0

    print("Deployed data is stale; dispatching the market refresh workflow.")
    request_json(
        f"{API}/repos/{REPO}/actions/workflows/{WORKFLOW_FILE}/dispatches",
        method="POST",
        body={"ref": "main"},
    )
    print("Market refresh dispatch accepted.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
