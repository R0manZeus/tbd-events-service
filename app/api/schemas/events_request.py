from pydantic import BaseModel, ConfigDict, Field, field_validator

CURRENCIES = {"USD", "EUR", "GBP", "JPY", "AUD", "NZD", "CAD", "CHF"}


class ScheduleUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    currency: str
    next_decision_date: str
    next_decision_datetime: str | None = None

    @field_validator("currency")
    @classmethod
    def currency_valid(cls, v):
        v = v.upper()
        if v not in CURRENCIES:
            raise ValueError("Unsupported currency")
        return v


class MacroScheduleUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    currency: str
    indicator: str
    release_datetime: str

    @field_validator("currency")
    @classmethod
    def currency_valid(cls, v):
        v = v.upper()
        if v not in CURRENCIES:
            raise ValueError("Unsupported currency")
        return v


class CatalystEventInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    currency: str
    event_type: str
    title: str = Field(min_length=1, max_length=240)
    impact: str = "high"
    event_datetime: str

    @field_validator("currency")
    @classmethod
    def currency_valid(cls, v):
        v = v.upper()
        if v not in CURRENCIES:
            raise ValueError("Unsupported currency")
        return v

    @field_validator("event_type")
    @classmethod
    def type_valid(cls, v):
        v = v.lower().strip()
        if v not in {"rate_decision", "speech", "press_conference", "meeting", "symposium", "other"}:
            raise ValueError("Invalid event_type")
        return v

    @field_validator("title")
    @classmethod
    def title_clean(cls, v):
        return v.strip()


class NewsItemInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    currency: str
    event_type: str
    headline: str = Field(min_length=1, max_length=500)
    direction: str | None = None

    @field_validator("currency")
    @classmethod
    def currency_valid(cls, v):
        v = v.upper()
        if v not in CURRENCIES:
            raise ValueError("Unsupported currency")
        return v
