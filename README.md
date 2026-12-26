# TechBD Complaint Agent

An AI-powered support ticket triage system for a fictional Bangladeshi mobile operator, TechBD.

Customers write in **Bangla, Banglish, or English**. The system understands each message with
Gemini, then applies company rules in plain code: it looks up the customer, routes the ticket
to the right team, sets a response deadline, checks for known network outages, and replies.

Customers use a **web page** to send complaints and check their tickets; the page talks to a
FastAPI backend that runs the same pipeline.

## Design principle: AI understands, code decides

| Step | Done by | Why |
|---|---|---|
| Validate phone number | Code | Exact rule (BD format `01[3-9]XXXXXXXX`) |
| Look up customer | Code | Facts come from the database |
| Read the free-text message | **AI** | Messy human language, three languages |
| Answer balance / data questions | Code | Numbers must be exact, never guessed |
| Priority boost, team, SLA deadline | Code | Business policy the company controls |
| Match known outages | Code | Lookup against the outage table |

AI is called only when needed: invalid numbers are rejected before any AI call,
and already-processed tickets are skipped, so re-runs never pay twice.

## Example

| Customer wrote | Result |
|---|---|
| `amar balance koto ache?` | Auto-resolved from the database: "your balance is 250 taka…" |
| `No 4G at all in Uttara Sector 7… fix it NOW` | NETWORK · HIGH · matched to known outage in Uttara |
| `গতকাল থেকে ধানমন্ডিতে বারবার কল ড্রপ হচ্ছে` | NETWORK · HIGH · Dhanmondi → Network Operations, 4h SLA |
| `why was I charged 99 taka twice` (postpaid) | BILLING · raised to HIGH for postpaid → Billing team |

## Project structure

```
app/
  config.py     settings from environment variables
  schemas.py    structured output schema for the AI (Pydantic)
  db.py         SQLite: customers, outages, tickets
  rules.py      company policy: validation, routing, SLA, replies
  triage.py     the only module that calls Gemini (with retries)
  pipeline.py   processes each ticket end to end
  api.py        FastAPI backend: create and look up tickets
web/            customer page (HTML, CSS, JavaScript)
data/           sample customers, outages, and inbox
tests/          tests for the business rules and the API (Gemini is faked)
main.py         command-line entry point (batch processing)
```

## Run it

You need Python 3.11+ and a free [Gemini API key](https://aistudio.google.com/apikey).

```bash
git clone https://github.com/Sazid-Bayezid/techbd-complaint-agent.git
cd techbd-complaint-agent
python -m venv .venv
.venv\Scripts\activate          # Windows  (Mac/Linux: source .venv/bin/activate)
pip install -r requirements.txt
copy .env.example .env          # Mac/Linux: cp .env.example .env
```

Open `.env` and put your Gemini API key in it. Then:

| To... | Run | Then |
|---|---|---|
| Use the web app | `uvicorn app.api:app --reload` | open http://127.0.0.1:8000 (API docs at `/docs`) |
| Process the sample inbox | `python main.py` | 11 sample tickets are triaged and saved |
| Run the tests | `python -m pytest` | no API key needed (Gemini is faked) |

## Tech

Python · Google Gemini (`gemini-3.1-flash-lite`, structured output) · Pydantic · FastAPI · SQLite · HTML/CSS/JavaScript · pytest

## Roadmap

- [x] Triage engine
- [x] Web app: customer page (FastAPI)
- [ ] Manager dashboard with approval step
- [ ] Failure handling and fallbacks
- [ ] MCP integration with CRM and outage systems
- [ ] Monitoring, safety, and deployment