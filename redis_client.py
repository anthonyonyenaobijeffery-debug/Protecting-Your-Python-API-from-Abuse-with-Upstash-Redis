"""
Upstash Redis connection.

Upstash Redis speaks the standard Redis protocol, so the regular
`redis-py` client works with it directly — no Upstash-specific SDK
needed. The only Upstash-specific detail is the connection string
itself (rediss:// with TLS already baked in).
"""
import redis

from config import REDIS_URL

# decode_responses=True makes redis-py hand back plain Python strings
# instead of bytes, which keeps rate_limiter.py simpler.
redis_client = redis.from_url(REDIS_URL, decode_responses=True)
