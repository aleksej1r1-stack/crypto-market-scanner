"""Frozen volume-universe selection rules used by TASK-003."""
from __future__ import annotations
from typing import Iterable

MIN_24H_QUOTE_VOLUME_USDT=5_000_000.0
TOP_N=500
MAX_POSITIONS=15
RSI_TARGET=55.0
STABLECOINS={"USDC","BUSD","FDUSD","TUSD","DAI","USDP","USDE","USDS","PYUSD","FRAX","USDD","UST","USTC","LUSD","GUSD","EUR","EURT","EURC","EURS","XAUT","PAXG","USD1"}
WRAPPED_BRIDGED={"WBTC","BTCB","WETH","WBNB","WBETH","BETH","WSTETH","RENBTC","HBTC","TBTC","BTCST","BBTC","WAVAX","WFTM","WONE","WMATIC","WGLMR","WROSE","WCELO","WTRX","WNEAR","WADA","WXTZ"}
LEVERAGED_SUFFIXES=("UP","DOWN","BULL","BEAR","3L","3S","5L","5S")

def rolling_quote_volume(closed_4h_quote_volumes):
    values=list(closed_4h_quote_volumes)
    if len(values)<6: return None
    return sum(float(x) for x in values[-6:])

def is_excluded_asset(asset):
    asset=str(asset).upper()
    return (asset in STABLECOINS or asset in WRAPPED_BRIDGED
            or asset.endswith(LEVERAGED_SUFFIXES))

def volume_universe(rows,top_n=TOP_N):
    eligible=[(str(s).upper(),float(v)) for s,v in rows
              if v is not None and float(v)>=MIN_24H_QUOTE_VOLUME_USDT]
    eligible.sort(key=lambda x:(-x[1],x[0]))
    return [s for s,_ in eligible[:top_n]]

def signal_sort_key(signal):
    return (-float(signal["spread"]),-float(signal["slope"]),
            abs(float(signal["rsi"])-RSI_TARGET),
            -float(signal["volume"]),str(signal["symbol"]).upper())

def select_available_signals(signals,open_positions,max_positions=MAX_POSITIONS,
                             exits_at_next_open=0):
    slots=max(0,max_positions-int(open_positions)+int(exits_at_next_open))
    return sorted(signals,key=signal_sort_key)[:slots]
