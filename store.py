"""
In-memory data store for the "items" resource.

This deliberately skips a real database. The article is about
protecting an API with rate limiting, not about persistence, so the
CRUD storage stays as simple as possible: a dict guarded by a lock.
Nothing here knows about HTTP or Redis, so it could be swapped for a
real database later without touching app.py or rate_limiter.py.
"""
import itertools
import threading
from typing import Optional

_items: dict[int, dict] = {}
_id_counter = itertools.count(1)
_lock = threading.Lock()


def list_items() -> list[dict]:
    with _lock:
        return list(_items.values())


def get_item(item_id: int) -> Optional[dict]:
    with _lock:
        return _items.get(item_id)


def create_item(name: str, description: str = "") -> dict:
    with _lock:
        item_id = next(_id_counter)
        item = {"id": item_id, "name": name, "description": description}
        _items[item_id] = item
        return item


def update_item(
    item_id: int, name: Optional[str] = None, description: Optional[str] = None
) -> Optional[dict]:
    with _lock:
        item = _items.get(item_id)
        if item is None:
            return None
        if name is not None:
            item["name"] = name
        if description is not None:
            item["description"] = description
        return item


def delete_item(item_id: int) -> bool:
    with _lock:
        return _items.pop(item_id, None) is not None
