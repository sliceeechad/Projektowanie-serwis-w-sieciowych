import os
import json
import threading
import time

from typing import List

import status
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

app = FastAPI()

# --- KONFIGURACJA CORS ---
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- MIDDLEWARE do pomiaru czasu ---
@app.middleware("http")
async def add_process_time_header(request: Request, call_next):
    start = time.time()
    response = await call_next(request)
    process_time = time.time() - start
    response.headers["X-Process-Time"] = f"{process_time:.6f}"
    return response

# --- MIDDLEWARE do ochrony /admin ---
API_KEY = os.getenv("API_KEY", "testkey123")

@app.middleware("http")
async def admin_guard(request: Request, call_next):
    if request.url.path.startswith("/admin"):
        key = request.headers.get("X-API-Key")
        if key != API_KEY:
            return JSONResponse(status_code=status.HTTP_401_UNAUTHORIZED, content={"detail": "Unauthorized"})
    response = await call_next(request)
    return response

# --- ENDPOINTY PODSTAWOWE ---
@app.get("/health")
def health():
    return {"status": "ok"}

@app.get("/admin/secret")
def admin_secret():
    return {"secret": "to jest tajemnica admina"}

# --- FUNKCJE DANYCH ---
DATA_FILE = "data.json"

def load_data():
    if not os.path.exists(DATA_FILE):
        with open(DATA_FILE, "w") as f:
            json.dump({"items": [], "next_id": 1, "books": [], "next_book_id": 1}, f)
    with open(DATA_FILE, "r") as f:
        return json.load(f)

def save_data(data):
    with open(DATA_FILE, "w") as f:
        json.dump(data, f, indent=2)

# --- MODEL ITEM ---
class Item(BaseModel):
    id: int | None = None
    name: str
    description: str | None = None

# --- CRUD /items ---
@app.get("/items")
def list_items():
    data = load_data()
    return data.get("items", [])

@app.post("/items", status_code=201)
def create_item(item: Item):
    data = load_data()
    item.id = data.get("next_id", 1)
    data.setdefault("items", []).append(item.dict())
    data["next_id"] = item.id + 1
    save_data(data)
    return item

@app.get("/items/{item_id}")
def get_item(item_id: int):
    data = load_data()
    for it in data.get("items", []):
        if it["id"] == item_id:
            return it
    raise HTTPException(status_code=404, detail="Item not found")

@app.put("/items/{item_id}")
def update_item(item_id: int, item: Item):
    data = load_data()
    items = data.setdefault("items", [])
    for idx, it in enumerate(items):
        if it["id"] == item_id:
            item.id = item_id
            items[idx] = item.dict()
            save_data(data)
            return item
    raise HTTPException(status_code=404, detail="Item not found")

@app.delete("/items/{item_id}", status_code=204)
def delete_item(item_id: int):
    data = load_data()
    items = data.setdefault("items", [])
    for idx, it in enumerate(items):
        if it["id"] == item_id:
            del items[idx]
            save_data(data)
            from fastapi.responses import Response
            return Response(status_code=204)
    raise HTTPException(status_code=404, detail="Item not found")

# --- 🆕 CRUD /books ---
class Book(BaseModel):
    id: int | None = None
    title: str
    author: str | None = None
    year: int | None = None

@app.get("/books")
def list_books():
    data = load_data()
    return data.get("books", [])

@app.post("/books", status_code=201)
def create_book(book: Book):
    data = load_data()
    book.id = data.get("next_book_id", 1)
    data.setdefault("books", []).append(book.dict())
    data["next_book_id"] = book.id + 1
    save_data(data)
    return book

@app.get("/books/{book_id}")
def get_book(book_id: int):
    data = load_data()
    for b in data.get("books", []):
        if b["id"] == book_id:
            return b
    raise HTTPException(status_code=404, detail="Book not found")

@app.put("/books/{book_id}")
def update_book(book_id: int, book: Book):
    data = load_data()
    books = data.setdefault("books", [])
    for idx, b in enumerate(books):
        if b["id"] == book_id:
            book.id = book_id
            books[idx] = book.dict()
            save_data(data)
            return book
    raise HTTPException(status_code=404, detail="Book not found")

@app.delete("/books/{book_id}", status_code=204)
def delete_book(book_id: int):
    data = load_data()
    books = data.setdefault("books", [])
    for idx, b in enumerate(books):
        if b["id"] == book_id:
            del books[idx]
            save_data(data)
            from fastapi.responses import Response
            return Response(status_code=204)
    raise HTTPException(status_code=404, detail="Book not found")
