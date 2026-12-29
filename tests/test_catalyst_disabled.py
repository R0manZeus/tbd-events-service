from app.services.catalyst_service import (
    fetch_external_calendar,
    refresh_catalysts,
    seed_cb_schedule,
    seed_macro_schedule_for_month,
)


def test_automatic_calendar_import_remains_disabled():
    assert fetch_external_calendar() == []
    assert seed_cb_schedule()["status"] == "disabled"
    assert seed_macro_schedule_for_month()["status"] == "disabled"
    assert refresh_catalysts()["status"] == "disabled"
