"""
Centralized configuration loaded from environment variables.

Keeping all os.environ access in this one module means every external
dependency the app has (Redis, rate limit numbers) is visible in one
place, instead of scattered across the codebase.
"""
import os

# Upstash gives you a single connection string on your database's
# dashboard (Details tab -> "Connect" -> Redis URL). It already bundles
# the username, password, host, and port, and uses the `rediss://`
# scheme so the connection is TLS-encrypted.
REDIS_URL = os.environ.get("UPSTASH_REDIS_URL", "")

# How many requests a single client (identified by IP address) may
# make within one time window before being rate-limited.
RATE_LIMIT_MAX_REQUESTS = int(os.environ.get("RATE_LIMIT_MAX_REQUESTS", 10))
RATE_LIMIT_WINDOW_SECONDS = int(os.environ.get("RATE_LIMIT_WINDOW_SECONDS", 60))

if not REDIS_URL:
    raise RuntimeError(
        "UPSTASH_REDIS_URL is not set. Copy .env.example to .env, fill in "
        "your Upstash connection string, then export the variables (e.g. "
        "`export $(cat .env | xargs)`) before running the app."
    )
