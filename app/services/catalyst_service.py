"""External calendar refresh intentionally disabled: admin-managed schedule is the source of truth."""


def fetch_external_calendar(*args, **kwargs):
    return []


def seed_cb_schedule(*args, **kwargs):
    return {"status": "disabled", "message": "Use the admin-managed Economic Schedule"}


def seed_macro_schedule_for_month(*args, **kwargs):
    return {"status": "disabled", "message": "Use the admin-managed Economic Schedule"}


def refresh_catalysts(*args, **kwargs):
    return {"status": "disabled", "message": "Catalysts are managed only via Admin Panel"}
