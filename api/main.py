"""POST /api/check takes a message and returns its scam score and reasons."""
import mimetypes
import os
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from detector.explain import NotEnoughText, explain, feature_names

app = FastAPI(title="Fake job offer detector")
feature_names()  # loads the model too: fail at startup, not on the first visitor

app.add_middleware(GZipMiddleware)
# Only needed when the page is hosted on a different address from the API.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o for o in os.getenv("ALLOWED_ORIGINS", "").split(",") if o],
    allow_methods=["POST"],
    allow_headers=["Content-Type"],
)


MAX_LENGTH = 20_000  # letters in one message, the same limit as in web/src/checkMessage.js
MAX_BODY = MAX_LENGTH * 12 + 1_000  # one letter takes at most 12 bytes in JSON, as in "\\ud83d\\ude00"


class LimitBody:
    """Stop reading a request once it is too big. The limit on `text` is only checked
    after the whole request is in memory, and the free server has little of that."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        size = 0

        async def counted():
            nonlocal size
            message = await receive()
            size += len(message.get("body", b""))
            if size > MAX_BODY:
                raise HTTPException(413, "The message is too long.")
            return message

        await self.app(scope, counted if scope["type"] == "http" else receive, send)


app.add_middleware(LimitBody)


class Message(BaseModel):
    text: str = Field(min_length=20, max_length=MAX_LENGTH)


class Sign(BaseModel):
    kind: Literal["clue", "word"]
    title: str
    quote: str | None


class Reason(Sign):
    push: float


class Verdict(BaseModel):
    score: int
    level: Literal["low", "caution", "danger"]
    reasons: list[Reason]
    also_spotted: list[Sign]
    not_found: list[str]


@app.get("/api/health")
def health():
    return {"ok": True}


@app.post("/api/check")
def check(message: Message) -> Verdict:
    try:
        return Verdict(**explain(message.text))
    except NotEnoughText:
        raise HTTPException(422, "There is not enough readable English text to judge.") from None


# Phones only install a page as an app if its manifest comes with this type.
mimetypes.add_type("application/manifest+json", ".webmanifest")

# Files whose name never changes must be asked for again each time, or a phone
# could keep an old version. Built files have a hash in their name, so a copy
# can be kept for a year: a new version gets a new name.
ALWAYS_FRESH = {"/", "/index.html", "/sw.js", "/manifest.webmanifest"}


def cache_header(path: str) -> str | None:
    if path in ALWAYS_FRESH:
        return "no-cache"
    if path.startswith("/assets/"):
        return "public, max-age=31536000, immutable"
    return None


@app.middleware("http")
async def add_cache_header(request: Request, call_next):
    response = await call_next(request)
    header = cache_header(request.url.path)
    if header and response.status_code == 200:
        response.headers["Cache-Control"] = header
    return response


# In production the same server also serves the built React page.
WEB = Path(__file__).resolve().parent.parent / "web/dist"
if WEB.exists():
    app.mount("/", StaticFiles(directory=WEB, html=True))
