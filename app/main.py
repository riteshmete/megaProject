"""Creates the FastAPI app: error handling, the page, and the API routes."""

import logging
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles

from app.rate_limit import TooManyRequestsError
from app.routes import router
from app.services.ai import AIError
from app.services.pdf_reader import InvalidInputError

load_dotenv()                             # read GROQ_API_KEY from .env
logging.basicConfig(level=logging.INFO)   # show our log messages in the terminal

# The static folder sits next to this file, wherever the app is started from
STATIC_DIR = Path(__file__).parent / "static"

app = FastAPI(title="OpenLaw")
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
app.include_router(router)


# ---------- Error handling ----------
@app.exception_handler(InvalidInputError)
async def handle_invalid_input(request: Request, error: InvalidInputError):
    # Our own checks failed: send the message as plain text, shown in the red box
    return PlainTextResponse(str(error), status_code=400)


@app.exception_handler(TooManyRequestsError)
async def handle_too_many_requests(request: Request, error: TooManyRequestsError):
    return PlainTextResponse(str(error), status_code=429)


@app.exception_handler(AIError)
async def handle_ai_error(request: Request, error: AIError):
    return PlainTextResponse(str(error), status_code=503)


@app.exception_handler(Exception)
async def handle_unexpected(request: Request, error: Exception):
    # Anything we didn't expect: log the details for us, show a short message to the user
    logging.getLogger("openlaw").exception("Unexpected error")
    return PlainTextResponse("Something went wrong. Please try again.", status_code=500)


# ---------- Page ----------
@app.get("/")
def home_page():
    return FileResponse(STATIC_DIR / "index.html")
