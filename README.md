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
| Write a personal reply (billing, urgent) | **AI** drafts, **human** approves | Wording matters; AI must never promise refunds |

AI is called only when needed: invalid numbers are rejected before any AI call,
and already-processed tickets are skipped, so re-runs never pay twice.

## Human in the loop: AI drafts, a manager approves

Billing complaints and urgent tickets get a personal reply drafted by AI in the customer's own
language. The draft is **never sent automatically**: the ticket pauses as `pending_approval`
until a manager edits and approves it (or rejects it) on the dashboard. The customer gets an
honest acknowledgement right away. The pause is stored in the database, so it survives
restarts, and approvals are race-safe: a second click on the same ticket gets `409 Conflict`.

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
  triage.py     the only module that calls Gemini: triage and reply drafts (timeouts, retries)
  pipeline.py   processes each ticket end to end
  api.py        FastAPI backend: customer and manager endpoints
web/            customer page and manager dashboard (HTML, CSS, JavaScript)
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
| Review AI drafts as a manager | (same server) | open http://127.0.0.1:8000/manager.html |
| Process the sample inbox | `python main.py` | 11 sample tickets are triaged and saved |
| Run the tests | `python -m pytest` | no API key needed (Gemini is faked) |

## Tech

Python · Google Gemini (`gemini-3.1-flash-lite`, structured output) · Pydantic · FastAPI · SQLite · HTML/CSS/JavaScript · pytest

## Roadmap

- [x] Triage engine
- [x] Web app: customer page (FastAPI)
- [x] Manager dashboard with approval step
- [ ] Failure handling and fallbacks
- [ ] MCP integration with CRM and outage systems
- [ ] Monitoring, safety, and deployment