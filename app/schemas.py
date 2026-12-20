from enum import Enum

from pydantic import BaseModel, Field


class Category(str, Enum):
    NETWORK = "NETWORK"
    BILLING = "BILLING"
    SIM = "SIM"
    ACCOUNT_INFO = "ACCOUNT_INFO"
    OTHER = "OTHER"


class Priority(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"


class Language(str, Enum):
    BANGLA = "BANGLA"
    BANGLISH = "BANGLISH"
    ENGLISH = "ENGLISH"


class Triage(BaseModel):
    category: Category
    priority: Priority
    language: Language
    location: str | None = Field(description="Area name in English letters (e.g. Mirpur), or null if none")
    summary: str = Field(description="One short English sentence describing the customer's problem")