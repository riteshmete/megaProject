# OpenLaw

Upload a legal document (PDF) and get it explained in simple words. Made for Indian legal
documents, in English, Hindi, Marathi and other languages.

## What it does

- Explains the document: summary, parties, dates, money, clauses, and things to look at carefully
- Shows which party the document favors, and why
- Answers questions about the document
- Lets you download the explanation as a text file, or print it
- Has a sample document, so you can look around without uploading anything

## Project structure

```
app/
  main.py               creates the FastAPI app, the page and the error messages
  routes.py             the API endpoints: /analyze and /ask
  schemas.py            the shapes of the data
  services/
    ai.py               talks to the Groq AI
    pdf_reader.py       checks the PDF and reads its text
  templates/index.html  the page
  static/               the page's CSS, JavaScript and sample document
tests/                  automatic tests (they don't use the real AI)
Project_Testing/        sample PDFs to try
```

## Run it on your computer

You need Python 3.11 or newer, and a free API key from [Groq](https://console.groq.com/keys).

```bash
pip install -r requirements.txt
```

Copy `.env.example` to `.env` and put your key in it. Then start the app:

```bash
uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000. The API docs are at http://127.0.0.1:8000/docs.

To run the tests: `python -m pytest`

## Limits

- PDFs up to 10 MB. Scanned PDFs (only images) don't work, because there is no text to read.
- Groq's free plan allows about 8,000 tokens per minute, so only the first 8-10 pages of a
  long document are analyzed. The page tells you when this happens. On a paid plan you can
  raise `MAX_TEXT_BYTES` in `app/services/pdf_reader.py`.
- The document's text is sent to Groq to be explained. OpenLaw itself doesn't save it.

## Deploy to Render

`render.yaml` has all the settings. Add your `GROQ_API_KEY` under Environment Variables.

## Disclaimer

The explanations are written by AI and are for information only. This is not legal advice.
