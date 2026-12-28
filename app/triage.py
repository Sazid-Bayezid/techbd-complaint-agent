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

DRAFT_INSTRUCTIONS = """You write replies for TechBD customer care in Bangladesh.
Write a short, polite reply (at most 80 words) to the customer's message.
Write in the reply language you are given: Bangla script for BANGLA,
Bangla in English letters for BANGLISH, English for ENGLISH.
Say sorry for the trouble and that the right team is checking it.
Never promise refunds, compensation, amounts, or dates. Never ask for passwords or PINs.
End with: TechBD Customer Care"""


@cache
def get_client():
    # Created on first use, not at import, so tests can run without an API key.
    return genai.Client(
        api_key=GEMINI_API_KEY,
        http_options=types.HttpOptions(
            timeout=15000,  # milliseconds: give up on a stuck call after 15 s (Gemini answers 504)
            retry_options=types.HttpRetryOptions(attempts=4, http_status_codes=[429, 500, 503, 504]),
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


def draft_reply(message, customer_name, language):
    prompt = (
        f"Customer name: {customer_name or 'unknown'}\n"
        f"Reply language: {language}\n"
        f"Customer message: {message}"
    )
    response = get_client().models.generate_content(
        model=GEMINI_MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(
            system_instruction=DRAFT_INSTRUCTIONS,
            temperature=0.3,
        ),
    )
    return response.text.strip()