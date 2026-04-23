from __future__ import annotations

import json


def dumps_int_list(values: list[int] | tuple[int, ...] | None) -> str | None:
    if values is None:
        return None
    return json.dumps([int(value) for value in values], ensure_ascii=False, separators=(",", ":"))


def loads_int_list(value: str | None) -> list[int]:
    if not value:
        return []
    data = json.loads(value)
    if not isinstance(data, list):
        raise ValueError("cache_message_ids must be a JSON array")
    return [int(item) for item in data]

