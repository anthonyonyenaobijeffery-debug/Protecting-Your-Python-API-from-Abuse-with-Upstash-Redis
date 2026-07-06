# Protecting a Python API from Abuse with Upstash Redis

A small Flask CRUD API (`/items`) where every route is protected by a
Redis-backed rate limiter. Each client IP gets a fixed number of
requests per time window; going over it returns a `429` instead of
letting the request through.

## File structure

```
python-api-rate-limiting/
├── app.py             # Flask routes (HTTP layer)
├── rate_limiter.py    # Redis-backed rate limit logic + decorator
├── redis_client.py    # Upstash Redis connection
├── store.py           # In-memory CRUD storage for items
├── config.py           # Environment variable loading
├── requirements.txt
└── .env.example
```

## 1. Create an Upstash Redis database (free tier)

1. Go to https://console.upstash.com and sign up or log in.
2. Click **Create Database**.
3. Give it a name, pick a region close to you, and choose the **Free**
   plan.
4. Once created, open the database and go to the **Details** tab.
5. Copy the **Redis URL** — it starts with `rediss://` and already
   contains your username, password, host, and port.

## 2. Configure the app

Copy `.env.example` to `.env` and paste in your Redis URL:

```
UPSTASH_REDIS_URL=rediss://default:your-password@your-endpoint.upstash.io:6379
RATE_LIMIT_MAX_REQUESTS=10
RATE_LIMIT_WINDOW_SECONDS=60
```

> Note: this app reads config with plain `os.environ`, not a library
> like `python-dotenv`. Export the variables into your shell before
> running the app, for example:
> `export $(cat .env | xargs)`

## 3. Install dependencies

```bash
pip install -r requirements.txt
```

## 4. Run the app

```bash
python app.py
```

The API is now live at `http://localhost:5000`.

## 5. Try it out

```bash
# Create an item
curl -X POST http://localhost:5000/items \
  -H "Content-Type: application/json" \
  -d '{"name": "First item", "description": "Testing the API"}'

# List items
curl http://localhost:5000/items

# Get one item
curl http://localhost:5000/items/1

# Update an item
curl -X PUT http://localhost:5000/items/1 \
  -H "Content-Type: application/json" \
  -d '{"description": "Updated description"}'

# Delete an item
curl -X DELETE http://localhost:5000/items/1
```

Call any endpoint more than `RATE_LIMIT_MAX_REQUESTS` times within
`RATE_LIMIT_WINDOW_SECONDS` and you'll get:

```json
{
  "error": "rate_limit_exceeded",
  "message": "Too many requests. Limit is 10 requests per 60 seconds.",
  "retry_after_seconds": 37
}
```

with HTTP status `429` and a `Retry-After` header.

## How the rate limiting works

Every request increments a Redis counter keyed by the caller's IP
address and the current time window (`ratelimit:<ip>:<window>`). The
first request in a window sets that key to expire automatically once
the window ends, so Redis handles cleanup with no extra code. Once the
counter passes the configured max, further requests in that window are
rejected. See the comments in `rate_limiter.py` for the full walkthrough.

