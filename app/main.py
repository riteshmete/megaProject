"""Creates the FastAPI app: the page, the API routes, and the error messages."""

import logging
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app.routes import router
from app.services.ai import AIError
from app.services.pdf_reader import InvalidInputError

load_dotenv()                             # read GROQ_API_KEY from .env
logging.basicConfig(level=logging.INFO)   # show our log messages in the terminal

# These folders sit next to this file, wherever the app is started from
APP_DIR = Path(__file__).parent

app = FastAPI(title="OpenLaw")
app.mount("/static", StaticFiles(directory=APP_DIR / "static"), name="static")
app.include_router(router)


@app.get("/")
def home_page():
    return FileResponse(APP_DIR / "templates" / "index.html")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"     # don't guess file types
    response.headers["X-Frame-Options"] = "SAMEORIGIN"         # other sites can't embed our page
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    return response


# ---------- Error handling ----------
# Every error is sent as {"error": "message"}, and the page shows that message.
@app.exception_handler(InvalidInputError)
async def handle_invalid_input(request: Request, error: InvalidInputError):
    return JSONResponse({"error": str(error)}, status_code=400)


@app.exception_handler(RequestValidationError)
async def handle_bad_request(request: Request, error: RequestValidationError):
    # FastAPI's own check failed, for example no file was sent
    return JSONResponse({"error": "Something is missing from the request."}, status_code=422)


@app.exception_handler(AIError)
async def handle_ai_error(request: Request, error: AIError):
    return JSONResponse({"error": str(error)}, status_code=503)


@app.exception_handler(Exception)
async def handle_unexpected(request: Request, error: Exception):
    # The details are printed in the terminal, the user only sees a short message
    return JSONResponse({"error": "Something went wrong. Please try again."}, status_code=500)
