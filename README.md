# Secured Items API

Module 5 exercise: CORS, rate limiting, input sanitization, and SQL-injection-safe queries.

```
secure-api/
├── app/
│   ├── main.py            ← CORS middleware + rate-limit middleware (10 requests/minute per IP)
│   ├── database.py
│   ├── models/item.py
│   └── routers/items.py   ← ItemCreate with the sanitizing validator, GET /items, POST /items
└── requirements.txt
```

## Run it

```
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Then open http://127.0.0.1:8000/docs.

## What's in it

| Protection | Where | What it does |
|---|---|---|
| CORS | `main.py` | Only `localhost:8501` (Streamlit) and `localhost:3000` (React) can call it from a browser, only with GET and POST |
| Rate limiting | `main.py` | Each IP gets 10 requests per minute, the 11th gets a `429 Too Many Requests` |
| Sanitization | `ItemCreate` in `routers/items.py` | Strips whitespace and removes HTML tags from `name` and `description` (stops stored XSS) |
| SQL injection | `GET /items` | Uses the ORM (parameterized). The docstring shows the unsafe f-string version and why it's dangerous |

## Quick checks

- POST `{"name": "<script>alert('hi')</script>  Laptop  ", "price": 999}` → saved name is `alert('hi')  Laptop` (tags gone, outside spaces trimmed)
- GET `/items?search='; DROP TABLE items; --` → just returns `[]`, the table is fine
- Call any endpoint 11 times within a minute → the 11th returns 429
