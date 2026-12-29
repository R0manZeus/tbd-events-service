import pytest
from pydantic import ValidationError

from app.api.schemas.events_request import CatalystEventInput, MacroScheduleUpdate, ScheduleUpdate


def test_catalyst_input_normalizes_and_rejects_bad_type():
    p = CatalystEventInput(
        currency="usd", event_type="SPEECH", title=" Test ", event_datetime="2026-12-20T10:00:00Z"
    )
    assert p.currency == "USD" and p.event_type == "speech" and p.title == "Test"
    with pytest.raises(ValidationError):
        CatalystEventInput(currency="USD", event_type="scrape", title="x", event_datetime="2026-12-20")


def test_schedule_currency_validation():
    with pytest.raises(ValidationError):
        ScheduleUpdate(currency="ABC", next_decision_date="2026-12-20")
    assert (
        MacroScheduleUpdate(currency="usd", indicator="CPI", release_datetime="2026-12-20").currency == "USD"
    )
