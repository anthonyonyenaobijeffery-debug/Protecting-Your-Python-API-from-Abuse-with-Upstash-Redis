"""
Fixed-window rate limiter backed by Upstash Redis.

Algorithm (fixed window counter):
1. Build a Redis key unique to both the client AND the current time
   window, e.g. "ratelimit:203.0.113.5:28819023" (the number is the
   Unix timestamp floor-divided by the window length in seconds).
2. INCR that key. Redis creates missing keys at 0 before incrementing,
   and INCR is atomic — concurrent requests from the same client can
   never race each other into an incorrect count.
3. On the first request in a new window (count == 1), set an EXPIRE
   equal to the window length. Redis then deletes the key on its own
   once the window ends — no cleanup job required.
4. Once the count exceeds the configured max, every further request
   in that window is rejected with a 429.
"""
import time
from functools import wraps

from flask import request, jsonify

from redis_client import redis_client
from config import RATE_LIMIT_MAX_REQUESTS, RATE_LIMIT_WINDOW_SECONDS


def _get_client_id() -> str:
    """Identify the caller by IP address.

    request.remote_addr is the direct connecting IP. If this app runs
    behind a reverse proxy or load balancer, read the
    'X-Forwarded-For' header instead so you limit the real client
    rather than the proxy.
    """
    return request.remote_addr or "unknown"


def is_rate_limited(client_id: str) -> tuple[bool, dict]:
    """Increment and check a client's request count for the current window.

    Returns (limited, info). `info` carries the numbers needed for
    both the JSON error body and the Retry-After header.
    """
    current_window = int(time.time()) // RATE_LIMIT_WINDOW_SECONDS
    redis_key = f"ratelimit:{client_id}:{current_window}"

    # --- This single INCR call is the entire rate-limit counter. ---
    request_count = redis_client.incr(redis_key)

    if request_count == 1:
        # First request seen in this window: start its TTL so the key
        # expires (and the counter resets) exactly when the window ends.
        redis_client.expire(redis_key, RATE_LIMIT_WINDOW_SECONDS)

    seconds_into_window = int(time.time()) % RATE_LIMIT_WINDOW_SECONDS
    seconds_remaining = RATE_LIMIT_WINDOW_SECONDS - seconds_into_window

    info = {
        "limit": RATE_LIMIT_MAX_REQUESTS,
        "remaining": max(0, RATE_LIMIT_MAX_REQUESTS - request_count),
        "retry_after": seconds_remaining,
    }
    return request_count > RATE_LIMIT_MAX_REQUESTS, info


def rate_limit(f):
    """Route decorator that enforces the rate limit before the view runs.

    Add @rate_limit under @app.route(...) on any endpoint you want
    protected. Rejected requests get a 429 and never reach the view
    function's own logic.
    """
    @wraps(f)
    def wrapper(*args, **kwargs):
        client_id = _get_client_id()
        limited, info = is_rate_limited(client_id)

        if limited:
            response = jsonify({
                "error": "rate_limit_exceeded",
                "message": (
                    f"Too many requests. Limit is {info['limit']} requests "
                    f"per {RATE_LIMIT_WINDOW_SECONDS} seconds."
                ),
                "retry_after_seconds": info["retry_after"],
            })
            response.status_code = 429
            response.headers["Retry-After"] = str(info["retry_after"])
            return response

        return f(*args, **kwargs)
    return wrapper
