# OpenLaw

Upload a legal document (PDF) and get it explained in simple words: who is involved, the dates, the money, what to watch out for, who the document favours, and which Indian laws may be relevant. You can also ask questions about it.

Works with English, Hindi and Marathi documents. Uses the [Groq](https://console.groq.com) AI.

> OpenLaw uses AI and can make mistakes. It is not legal advice.

## Project structure

```
openlaw/
├── app/
│   ├── main.py            creates the app: error handling, the page, the routes
│   ├── routes.py          the endpoints /analyze and /ask
│   ├── schemas.py         shapes of the data sent and received (also cleans up the AI's answer)
│   ├── rate_limit.py      max 10 documents and 60 questions per hour for each user
│   ├── services/
│   │   ├── ai.py          the instructions for the AI, and the calls to Groq
│   │   ├── laws.py        hand-checked list of Indian laws, with official India Code links
│   │   └── pdf_reader.py  checks the uploaded PDF and reads its text
│   └── static/            index.html, style.css, app.js (the page)
├── tests/                 pytest tests (they use a fake AI, so no API key is needed)
├── .github/workflows/     runs the tests on GitHub after every push
├── Project_Testing/       sample PDFs to try
├── pyproject.toml         dependencies and settings
└── render.yaml            deployment on Render
```

## How it works

1. You choose a PDF. `app.js` sends it to `/analyze`.
2. `pdf_reader.py` checks it (PDF, max 10 MB) and reads the text.
3. `ai.py` sends the text to Groq and gets back a JSON explanation.
4. The page shows the explanation. It also keeps the document text,
   and sends it with each question to `/ask`.

The server doesn't store anything: no database, no saved files.

**Laws that may be relevant:** the AI may only pick laws from the list in `laws.py`,
by their id. We throw away anything else and add the name and the official link from
our list ourselves, so the page never shows a made-up law or link. These are suggestions,
not legal advice. To add a law, find it on [India Code](https://indiacode.gov.in), open its
page and copy the address into `laws.py`.

If the AI fails or sends an answer we can't read, `ai.py` tries once more before
showing an error. Documents longer than 60,000 characters are cut, and the page says so.

## Run it

```bash
python -m venv venv
venv\Scripts\activate          # macOS/Linux: source venv/bin/activate
pip install -e ".[dev]"
copy .env.example .env         # macOS/Linux: cp .env.example .env
```

Put your Groq key in `.env`, then:

```bash
uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000

## Run the tests

```bash
pytest
```

## Deploy on Render

`render.yaml` is ready. Set `GROQ_API_KEY` in the Render dashboard.
