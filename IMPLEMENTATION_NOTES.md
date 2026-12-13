# Implementation notes

Extracted from `backend/app/api/routes/admin.py`, `backend/app/api/routes/currency.py`, `backend/app/services/catalyst_service.py`, and `news_service.py`. Events owns `cb_schedule`, `macro_schedule`, `catalyst_events` and `news_feed`.

Preserved behavior: schedules remain admin-managed; automatic external calendar fetch, seeding and catalyst refresh remain disabled. CB schedule retains one row per currency; macro schedule retains one row per currency/indicator; catalyst event types and high-impact compatibility field are preserved.

The source monolith's Scoring service wrote `news_feed`; this ownership moves to Events. A producer-facing admin endpoint is included, but Scoring must publish movement notifications to Events through an explicit event/API contract before that flow is considered integrated.

Proposed schema only; actual Supabase DDL and existing IDs/indexes/constraints were not included in the source archive.


Compatibility read routes include `/api/v1/currency/catalysts`, `/api/v1/currency/news-feed`, and `/api/v1/macro/cb-schedule`; admin schedule and catalyst routes retain their `/api/v1/admin/...` path family. Confirm any frontend calls that used alternate historical paths during gateway routing.
