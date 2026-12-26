from functools import cache

from google import genai
from google.genai import types

from app.config import GEMINI_API_KEY, GEMINI_MODEL
from app.schemas import Triage

INSTRUCTIONS = """You triage customer messages for TechBD, a mobile operator in Bangladesh.
Messages may be in English, Bangla, or Banglish (Bangla written in English letters).

Categories:
- NETWORK: no signal, slow or dropping internet, call drops
- BILLING: wrong or double charges, missing packs, refunds
- SIM: SIM activation, replacement, lost SIM, moving the number to another operator
- ACCOUNT_INFO: the customer only wants to know their balance, data left, or current plan
- OTHER: plan changes, offers, general questions, anything else

Priority:
- HIGH: service completely down, money lost, or the customer is very angry
- MEDIUM: service is degraded, or a billing question
- LOW: general questions and information requests"""


@cache
def get_client():
    # Created on first use, not at import, so tests can run without an API key.
    return genai.Client(
        api_key=GEMINI_API_KEY,
        http_options=types.HttpOptions(
            retry_options=types.HttpRetryOptions(attempts=4, http_status_codes=[429, 500, 503]),
        ),
    )


def triage(message):
    response = get_client().models.generate_content(
        model=GEMINI_MODEL,
        contents=message,
        config=types.GenerateContentConfig(
            system_instruction=INSTRUCTIONS,
            response_mime_type="application/json",
            response_schema=Triage,
            temperature=0,
        ),
    )
    return response.parsed