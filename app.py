
from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware

import uuid
import time
from collections import defaultdict

app = FastAPI()

# -----------------------
# CORS
# -----------------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["Retry-After"],
)

# -----------------------
# Assigned values
# -----------------------
TOTAL_ORDERS = 59
RATE_LIMIT = 20
WINDOW = 10

# -----------------------
# Memory storage
# -----------------------
idempotency_store = {}

client_requests = defaultdict(list)

# -----------------------
# Rate Limiting Middleware
# -----------------------
from collections import defaultdict
import time

client_buckets = defaultdict(lambda: {"start": 0, "count": 0})

@app.middleware("http")
async def rate_limit(request: Request, call_next):

    client = request.headers.get("X-Client-Id", "anonymous")
    now = time.time()

    bucket = client_buckets[client]

    # Start a new 10-second bucket
    if now - bucket["start"] >= WINDOW:
        bucket["start"] = now
        bucket["count"] = 0

    if bucket["count"] >= RATE_LIMIT:
        retry = max(1, int(WINDOW - (now - bucket["start"])))
        return JSONResponse(
            status_code=429,
            headers={"Retry-After": str(retry)},
            content={"detail": "Rate limit exceeded"},
        )

    bucket["count"] += 1

    response = await call_next(request)
    return response
# -----------------------
# POST /orders
# -----------------------
@app.post("/orders", status_code=201)
def create_order(Idempotency_Key: str = Header(...)):

    if Idempotency_Key in idempotency_store:
        return idempotency_store[Idempotency_Key]

    order = {
        "id": str(uuid.uuid4())
    }

    idempotency_store[Idempotency_Key] = order

    return order

# -----------------------
# GET /orders
# -----------------------
@app.get("/orders")
def list_orders(limit: int = 10, cursor: str = None):

    start = int(cursor) if cursor else 1

    end = min(start + limit - 1, TOTAL_ORDERS)

    items = [{"id": i} for i in range(start, end + 1)]

    next_cursor = None

    if end < TOTAL_ORDERS:
        next_cursor = str(end + 1)

    return {
        "items": items,
        "next_cursor": next_cursor
    }
