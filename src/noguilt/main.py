from fastapi import FastAPI, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.middleware.sessions import SessionMiddleware
from contextlib import asynccontextmanager

from .db import init_db, add_item, get_items, get_stats, get_category_breakdown, delete_item, get_streak

SECRET_KEY = "noguilt-dev-secret-change-in-prod"

CATEGORIES = [
    ("shopping", "🛍️ Shopping"),
    ("clothing", "👕 Clothing"),
    ("food", "🍔 Food & Drinks"),
    ("electronics", "💻 Electronics"),
    ("subscriptions", "📱 Subscriptions"),
    ("entertainment", "🎮 Entertainment"),
    ("home", "🏠 Home"),
    ("other", "✨ Other"),
]

CATEGORY_EMOJI = {k: v.split(" ")[0] for k, v in CATEGORIES}


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield


app = FastAPI(lifespan=lifespan)
app.add_middleware(SessionMiddleware, secret_key=SECRET_KEY)

templates = Jinja2Templates(directory="templates")


def format_price(p: float) -> str:
    return f"${p:,.2f}"


templates.env.globals["format_price"] = format_price
templates.env.globals["categories"] = CATEGORIES
templates.env.globals["category_emoji"] = CATEGORY_EMOJI


async def _stats_context():
    stats = await get_stats()
    streak = await get_streak()
    return {"stats": stats, "streak": streak}


async def _full_context():
    items = await get_items()
    ctx = await _stats_context()
    breakdown = await get_category_breakdown()
    max_cat = max((b["total"] for b in breakdown), default=1)
    return {"items": items, "breakdown": breakdown, "max_cat_total": max_cat, **ctx}


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    ctx = await _full_context()
    return templates.TemplateResponse(
        request,
        "index.html",
        ctx,
    )


@app.post("/add", response_class=HTMLResponse)
async def add(
    request: Request,
    what: str = Form(...),
    price: float = Form(...),
    category: str = Form("other"),
    note: str = Form(""),
):
    await add_item(what, price, category, note if note.strip() else None)
    ctx = await _full_context()
    resp = templates.TemplateResponse(
        request,
        "index.html",
        ctx,
    )
    resp.headers["HX-Trigger"] = "itemAdded"
    return resp


@app.delete("/delete/{item_id}", response_class=HTMLResponse)
async def delete(request: Request, item_id: int):
    await delete_item(item_id)
    ctx = await _full_context()
    resp = templates.TemplateResponse(
        request,
        "index.html",
        ctx,
    )
    return resp


@app.get("/stats", response_class=HTMLResponse)
async def stats_partial(request: Request):
    ctx = await _full_context()
    return templates.TemplateResponse(
        request,
        "index.html",
        ctx,
    )
