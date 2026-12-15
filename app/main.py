import time
from collections import defaultdict

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.database import Base, engine
from app.models import item  # imported so Base knows about the items table
from app.routers import items

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Secured Items API")

# ---------- CORS ----------
# only these frontends can call the API from a browser, and only with the methods we use
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:8501", "http://localhost:3000"],  # Streamlit, React
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "Authorization"],
)

# ---------- rate limiting ----------
RATE_LIMIT = 10      # requests
WINDOW_SECONDS = 60  # per minute
request_log: dict[str, list[float]] = defaultdict(list)  # ip -> times of recent requests


@app.middleware("http")
async def rate_limit(request: Request, call_next):
    ip = request.client.host if request.client else "unknown"
    now = time.time()

    # only keep the requests from the last 60 seconds
    request_log[ip] = [t for t in request_log[ip] if now - t < WINDOW_SECONDS]

    if len(request_log[ip]) >= RATE_LIMIT:
        return JSONResponse(
            status_code=429,
            content={"detail": "Too many requests - limit is 10 per minute"},
        )

    request_log[ip].append(now)
    return await call_next(request)


app.include_router(items.router)


@app.get("/")
def root():
    return {"app": "Secured Items API", "docs": "/docs"}
