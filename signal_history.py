"""Persistent, deduplicated server-side history derived from the statistics replay."""
from __future__ import annotations
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

STRATEGIES = (
    ("strategyA", "medium_term", "Medium-term", "4h"),
    ("swing", "swing", "Swing", "1d"),
    ("scalping", "scalping", "Scalping", "30m"),
)

def _timestamp(value):
    if isinstance(value, (int, float)):
        return int(value)
    if not isinstance(value, str) or not value:
        raise ValueError("signal timestamp is missing")
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ValueError("signal timestamp must include a timezone")
    return int(parsed.timestamp() * 1000)

def _iso(value):
    if value is None:
        return None
    return datetime.fromtimestamp(_timestamp(value) / 1000, timezone.utc).isoformat()

def _position_id(strategy_id, symbol, timeframe, signal_timestamp):
    raw = "|".join((strategy_id, symbol, timeframe, str(_timestamp(signal_timestamp))))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()

def _record(position_id, side, strategy_id, strategy, symbol, timeframe,
            signal_time, signal_price, status, completed_at=None):
    return {
        "id": position_id + ":" + side,
        "position_id": position_id,
        "strategy_id": strategy_id,
        "strategy": strategy,
        "symbol": symbol,
        "timeframe": timeframe,
        "side": side,
        "signal_time": _iso(signal_time),
        "signal_price": float(signal_price) if signal_price is not None else None,
        "status": status,
        "completed_at": _iso(completed_at) if completed_at is not None else None,
    }

def update_signal_history(payload, path="signal-history.json"):
    """Merge replay-confirmed trades and open positions into an append-only history."""
    history_path = Path(path)
    if history_path.exists():
        stored = json.loads(history_path.read_text(encoding="utf-8"))
        if not isinstance(stored, list):
            raise ValueError("signal-history.json must contain a JSON array")
    else:
        stored = []
    by_id = {}
    for item in stored:
        if not isinstance(item, dict) or not item.get("id"):
            raise ValueError("signal-history.json contains an invalid record")
        by_id[item["id"]] = item

    for section, strategy_id, strategy, timeframe in STRATEGIES:
        statistics = ((payload.get(section) or {}).get("statistics") or {})
        if not isinstance(statistics, dict):
            continue
        for trade in statistics.get("trade_history") or []:
            symbol = str(trade.get("symbol") or "")
            signal_time, exit_time = trade.get("signal_timestamp"), trade.get("exit_signal_timestamp")
            if not symbol or signal_time is None or exit_time is None:
                continue
            position_id = _position_id(strategy_id, symbol, timeframe, signal_time)
            by_id[position_id + ":LONG"] = _record(
                position_id, "LONG", strategy_id, strategy, symbol, timeframe,
                signal_time, trade.get("signal_price"), "completed", exit_time)
            by_id[position_id + ":EXIT"] = _record(
                position_id, "EXIT", strategy_id, strategy, symbol, timeframe,
                exit_time, trade.get("exit_signal_price"), "completed", exit_time)
            hold_id = position_id + ":HOLD"
            if hold_id in by_id:
                hold = dict(by_id[hold_id])
                hold["status"], hold["completed_at"] = "completed", _iso(exit_time)
                by_id[hold_id] = hold

        for position in statistics.get("open_positions") or []:
            symbol, signal_time = str(position.get("symbol") or ""), position.get("signal_timestamp")
            if not symbol or signal_time is None:
                continue
            position_id = _position_id(strategy_id, symbol, timeframe, signal_time)
            by_id[position_id + ":LONG"] = _record(
                position_id, "LONG", strategy_id, strategy, symbol, timeframe,
                signal_time, position.get("signal_price"), "active")
            if position.get("mark_timestamp") is not None and position.get("mark_price") is not None:
                by_id[position_id + ":HOLD"] = _record(
                    position_id, "HOLD", strategy_id, strategy, symbol, timeframe,
                    position["mark_timestamp"], position["mark_price"], "active")

    result = sorted(by_id.values(),
                    key=lambda item: (_timestamp(item["signal_time"]), item["id"]),
                    reverse=True)
    history_path.write_text(json.dumps(result, ensure_ascii=False, separators=(",", ":")) + "\n",
                            encoding="utf-8")
    payload["signalHistory"] = result
    return result
