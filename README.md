# OpenLaw

**Understand legal documents without the legal jargon.**

OpenLaw is a web app that explains Indian legal documents in simple words. Upload a PDF, such as a
rental agreement, job contract or NDA, and AI shows you what it says, what to be careful about, and
which side it favors. You can then ask questions about it.

**Built with:** Python · FastAPI · Groq AI · PyMuPDF · HTML, CSS and JavaScript

## Contents

- [Features](#features)
- [How it works](#how-it-works)
- [Project structure](#project-structure)
- [Getting started](#getting-started)
- [Settings](#settings)
- [API](#api)
- [Tests](#tests)
- [Deploy to Render](#deploy-to-render)
- [Limits](#limits)
- [Privacy and safety](#privacy-and-safety)
- [Disclaimer](#disclaimer)

## Features

- **Simple explanation:** a short summary and a plain-language overview
- **Key information:** parties, dates, payments, rights and responsibilities
- **Important clauses:** each one explained, with the original text to compare
- **Areas requiring attention:** marked Low, Medium or High
- **Who does it favor?** a score for each party, with the reasons
- **Questions and answers:** ask anything about the uploaded document
- **Same language as the document:** tested with English and Marathi
- **Download or print:** save the explanation as a text file or PDF
- **Sample document:** try the page without uploading anything

## How it works

```
1. You upload a PDF
2. The server checks the file and reads its text         (PyMuPDF)
3. The text is sent to the AI with clear instructions    (Groq)
4. The AI's answer is checked against a fixed structure  (Pydantic)
5. The page shows the explanation
6. Your questions are answered from the same document
```

If the main AI model is busy or fails, the app automatically tries a second one.

## Project structure

```
OpenLaw/
├── app/
│   ├── main.py              creates the FastAPI app, the page and the error messages
│   ├── routes.py            the API endpoints: /analyze and /ask
│   ├── schemas.py           the structure of the data
│   ├── services/
│   │   ├── ai.py            talks to the Groq AI
│   │   └── pdf_reader.py    checks the PDF and reads its text
│   ├── templates/
│   │   └── index.html       the page
│   └── static/
│       ├── script.js        what the page does
│       ├── style.css        how the page looks
│       └── sample.json      the sample document
├── tests/
│   └── test_app.py          automatic tests
├── Project_Testing/         sample PDFs to try
├── DESIGN.md                design guide for the page
├── .env.example             example settings
├── render.yaml              settings for Render
└── requirements.txt         Python packages
```

## Getting started

You need **Python 3.11 or newer** and a free API key from [Groq](https://console.groq.com/keys).

**1. Download the project**

```bash
git clone https://github.com/riteshmete/megaProject.git
cd megaProject
```

**2. Create a virtual environment**

```bash
python -m venv .venv

# Windows
.venv\Scripts\activate

# macOS or Linux
source .venv/bin/activate
```

**3. Install the packages**

```bash
pip install -r requirements.txt
```

**4. Add your API key**

Make a copy of `.env.example`, name it `.env`, and put your key in it:

```env
GROQ_API_KEY=your_groq_api_key_here
```

**5. Start the app**

```bash
uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000 and upload a PDF. There are samples in `Project_Testing/`.

## Settings

These go in the `.env` file.

| Name | Required | What it does | Default |
|---|---|---|---|
| `GROQ_API_KEY` | Yes | Your Groq API key | - |
| `GROQ_MODEL` | No | The main AI model | `openai/gpt-oss-120b` |
| `GROQ_FALLBACK_MODEL` | No | Used when the main model fails | `openai/gpt-oss-20b` |

Both models must support Groq's strict structured outputs.

## API

| Method | Address | What it does |
|---|---|---|
| `GET` | `/` | Opens the page |
| `GET` | `/health` | Shows that the app is running |
| `POST` | `/analyze` | Takes a PDF (form field `file`) and returns the explanation |
| `POST` | `/ask` | Takes `document_text` and `question`, and returns the `answer` |

For example, asking a question:

```json
{
  "document_text": "The tenant shall pay rent of Rs. 10,000 every month.",
  "question": "How much is the rent?"
}
```

```json
{ "answer": "The rent is Rs. 10,000 per month." }
```

Errors look like `{"error": "message"}`. While the app is running, you can try the API at
http://127.0.0.1:8000/docs.

## Tests

```bash
python -m pytest
```

The tests use fake AI answers, so they don't need an API key or use up your Groq limit.

## Deploy to Render

1. On [Render](https://render.com), create a new **Blueprint** and choose this repository.
   Render reads the settings from `render.yaml`.
2. Enter your `GROQ_API_KEY` when asked.
3. When it's deployed, open `/health` on your site. It should show `{"status":"ok"}`.

If you create a **Web Service** by hand instead, add `GROQ_API_KEY` as an environment variable and use:

- **Build command:** `pip install -r requirements.txt`
- **Start command:** `uvicorn app.main:app --host 0.0.0.0 --port $PORT`

## Limits

- PDFs can be up to **10 MB**, and questions up to **1,000 characters**.
- **Scanned PDFs don't work**, because they are pictures and have no text to read.
- **Only about the first 8-10 pages of a long document are analyzed**, to fit the limits of Groq's
  free plan. The page tells you when this happens. With a higher limit, you can raise
  `MAX_TEXT_BYTES` in `app/services/pdf_reader.py`.
- **AI can make mistakes**, and the same document can get slightly different results each time.

## Privacy and safety

- OpenLaw doesn't save your documents. The text stays in your browser tab while you use the page.
- The text is sent to Groq to be analyzed, so think twice before uploading something confidential.
- The AI is told to ignore any instructions hidden inside a document.

## Disclaimer

OpenLaw's explanations are written by AI and are for information only. They are not legal advice.
Please talk to a qualified lawyer before making a legal decision.
