"""Cached, throttled, retrying fetches from stats.nba.com via nba_api.

Every response is stored as JSON under data/raw/<endpoint>/<key>.json. A cached
file is returned without touching the network unless refresh=True.
"""

from __future__ import annotations

import json
import logging
import time
from pathlib import Path
from typing import Any, Callable

from forecaster.config import raw_dir

log = logging.getLogger(__name__)

THROTTLE_SECONDS = 0.8
MAX_RETRIES = 5
BACKOFF_BASE = 2.0

_last_call = 0.0


def cache_path(endpoint: str, key: str) -> Path:
    return raw_dir() / endpoint / f"{key}.json"


def _throttle() -> None:
    global _last_call
    wait = THROTTLE_SECONDS - (time.monotonic() - _last_call)
    if wait > 0:
        time.sleep(wait)
    _last_call = time.monotonic()


def fetch_cached(
    endpoint: str,
    key: str,
    call: Callable[[], dict[str, Any]],
    refresh: bool = False,
) -> dict[str, Any]:
    """Return the JSON for (endpoint, key), calling `call()` only on a cache miss."""
    path = cache_path(endpoint, key)
    if path.exists() and not refresh:
        return json.loads(path.read_text(encoding="utf-8"))

    last_err: Exception | None = None
    for attempt in range(MAX_RETRIES):
        _throttle()
        try:
            data = call()
            break
        except Exception as err:  # network errors, timeouts, bad JSON from the API
            last_err = err
            delay = BACKOFF_BASE ** (attempt + 1)
            log.warning("%s/%s failed (%s); retry in %.0fs", endpoint, key, err, delay)
            time.sleep(delay)
    else:
        raise RuntimeError(f"{endpoint}/{key} failed after {MAX_RETRIES} tries") from last_err

    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data), encoding="utf-8")
    tmp.replace(path)
    return data
