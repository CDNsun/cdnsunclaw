import json
from datetime import datetime, timezone
from typing import Any

TRUNCATE_MAX_CHARS = 12000

def ts() -> str:
    """UTC timestamp for log lines."""
    return datetime.now(timezone.utc).isoformat(timespec="seconds")

def debug_json(obj: Any) -> str:
    """Best-effort JSON for debug printing."""
    try:
        return json.dumps(obj, indent=2, ensure_ascii=False, default=str)
    except TypeError:
        return str(obj)

def truncate(s: str | None, max_chars: int = TRUNCATE_MAX_CHARS) -> str:
    if s is None:
        return ""
    if len(s) <= max_chars:
        return s
    return s[:max_chars] + f"\n... (truncated at char {TRUNCATE_MAX_CHARS}, {len(s)} chars total)"
