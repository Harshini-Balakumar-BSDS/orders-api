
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
@app.middleware("http")
async def rate_limit(request: Request, call_next):

    client = request.headers.get("X-Client-Id","anonymous")

    now = time.time()

    client_requests[client] = [
        t for t in client_requests[client]
        if now - t < WINDOW
    ]

    if len(client_requests[client]) >= RATE_LIMIT:

        retry = int(WINDOW - (now - client_requests[client][0])) + 1

        return JSONResponse(
            status_code=429,
            headers={"Retry-After": str(retry)},
            content={"detail":"Rate limit exceeded"}
        )

    client_requests[client].append(now)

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
