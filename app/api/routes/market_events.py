from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.schemas.events_request import (
    CatalystEventInput,
    MacroScheduleUpdate,
    NewsItemInput,
    ScheduleUpdate,
)
from app.core.auth import Principal, get_current_user
from app.core.database import get_session
from app.models.market_events import CatalystEvent, CentralBankSchedule, MacroSchedule, NewsItem
from app.services.entitlements import (
    Entitlements,
    get_identity_entitlements,
    require_events_admin,
)

router = APIRouter(tags=["Market calendar and news"])
admin_router = APIRouter(prefix="/admin", tags=["Events administration"])
BANKS = {
    "USD": "Federal Reserve",
    "EUR": "European Central Bank",
    "GBP": "Bank of England",
    "JPY": "Bank of Japan",
    "AUD": "Reserve Bank of Australia",
    "NZD": "Reserve Bank of New Zealand",
    "CAD": "Bank of Canada",
    "CHF": "Swiss National Bank",
}


@router.get("/macro/cb-schedule")
@router.get("/currency/cb-schedule")
async def cb_schedule(
    principal: Principal = Depends(get_current_user), s: AsyncSession = Depends(get_session)
):
    rows = (await s.scalars(select(CentralBankSchedule))).all()
    return {
        "schedules": [
            {
                "currency": r.currency,
                "next_decision_date": r.next_decision_date,
                "next_decision_datetime": r.next_decision_datetime,
                "bank_name": r.bank_name,
            }
            for r in rows
        ]
    }


@router.get("/calendar/events")
async def calendar_events(
    principal: Principal = Depends(get_current_user), s: AsyncSession = Depends(get_session)
):
    now = datetime.now(UTC).isoformat()
    catalysts = (
        await s.scalars(
            select(CatalystEvent)
            .where(CatalystEvent.event_datetime >= now)
            .order_by(CatalystEvent.event_datetime)
        )
    ).all()
    macros = (
        await s.scalars(
            select(MacroSchedule)
            .where(MacroSchedule.release_datetime >= now)
            .order_by(MacroSchedule.release_datetime)
        )
    ).all()
    return {
        "events": [
            {
                "id": r.id,
                "currency": r.currency,
                "event_type": r.event_type,
                "title": r.title,
                "impact": r.impact,
                "event_datetime": r.event_datetime,
                "source": "catalyst_events",
            }
            for r in catalysts
        ]
        + [
            {
                "id": r.id,
                "currency": r.currency,
                "event_type": "macro_release",
                "title": r.indicator,
                "event_datetime": r.release_datetime,
                "source": "macro_schedule",
            }
            for r in macros
        ]
    }


@router.get("/news-feed")
@router.get("/currency/news-feed")
async def news_feed(
    entitlements: Entitlements = Depends(get_identity_entitlements),
    limit: int = Query(30, ge=1, le=200),
    s: AsyncSession = Depends(get_session),
):
    rows = (
        await s.scalars(
            select(NewsItem)
            .where(
                NewsItem.currency.in_(
                    ["USD", "GBP"]
                    if entitlements.is_free
                    else ["USD", "EUR", "GBP", "JPY", "AUD", "NZD", "CAD", "CHF"]
                ),
                NewsItem.event_type.in_(["cb", "cot", "macro"]),
            )
            .order_by(NewsItem.created_at.desc())
            .limit(500)
        )
    ).all()
    seen = set()
    latest = []
    for r in rows:
        key = (r.currency, r.event_type)
        if key not in seen:
            seen.add(key)
            latest.append(
                {
                    "id": r.id,
                    "currency": r.currency,
                    "event_type": r.event_type,
                    "headline": r.headline,
                    "direction": r.direction,
                    "created_at": r.created_at,
                }
            )
        if len(latest) >= limit:
            break
    return {"news": latest}


@router.get("/currency/catalysts")
@router.get("/catalysts")
async def get_catalysts(
    entitlements: Entitlements = Depends(get_identity_entitlements), s: AsyncSession = Depends(get_session)
):
    from datetime import date, timedelta

    today = date.today()
    horizon = today + timedelta(days=90)
    free = entitlements.is_free
    ce = (await s.scalars(select(CatalystEvent))).all()
    ms = (await s.scalars(select(MacroSchedule))).all()
    events = []
    type_labels = {
        "rate_decision": "Rate Decision",
        "speech": "Speech",
        "press_conference": "Press Conference",
        "meeting": "Meeting",
        "symposium": "Symposium",
        "other": "Other",
    }
    indicator_labels = {
        "cpi": "CPI",
        "core_cpi": "Core CPI",
        "gdp": "GDP",
        "unemployment": "Unemployment Rate",
        "employment": "Employment Change (NFP)",
        "pmi_manufacturing": "PMI Manufacturing",
        "pmi_services": "PMI Services",
        "retail_sales": "Retail Sales",
    }
    for r in ce:
        raw = str(r.event_datetime or "").strip()
        iso = raw[:10] if len(raw) <= 10 else raw
        has_time = len(raw) > 10
        if not iso:
            continue
        dt = date.fromisoformat(iso[:10])
        if dt < today or dt > horizon or (free and r.currency not in {"USD", "GBP"}):
            continue
        label = type_labels.get(r.event_type, r.event_type.replace("_", " ").title())
        events.append(
            {
                "id": r.id,
                "currency": r.currency,
                "event_type": label,
                "title": r.title or label,
                "date": iso,
                "has_time": has_time,
                "source": "catalyst_events",
                "indicator": None,
            }
        )
    for r in ms:
        raw = str(r.release_datetime or "").strip()
        iso = raw[:10] if len(raw) <= 10 else raw
        has_time = len(raw) > 10
        if not iso:
            continue
        dt = date.fromisoformat(iso[:10])
        if dt < today or dt > horizon or (free and r.currency not in {"USD", "GBP"}):
            continue
        label = indicator_labels.get(r.indicator, r.indicator.replace("_", " ").title())
        events.append(
            {
                "id": r.id,
                "currency": r.currency,
                "event_type": label,
                "title": f"{r.currency} {label}",
                "date": iso,
                "has_time": has_time,
                "source": "macro_schedule",
                "indicator": r.indicator,
            }
        )
    events.sort(key=lambda e: e["date"])
    return {"catalysts": events}


@admin_router.post("/update-schedule")
async def update_cb_schedule(
    p: ScheduleUpdate,
    principal: Principal = Depends(require_events_admin),
    s: AsyncSession = Depends(get_session),
):
    r = await s.get(CentralBankSchedule, p.currency)
    if r is None:
        r = CentralBankSchedule(
            currency=p.currency, next_decision_date=p.next_decision_date, bank_name=BANKS[p.currency]
        )
        s.add(r)
    r.next_decision_date = p.next_decision_date
    r.next_decision_datetime = p.next_decision_datetime
    r.bank_name = BANKS[p.currency]
    await s.commit()
    return {"success": True, "currency": p.currency, "next_decision_date": p.next_decision_date}


@admin_router.post("/update-macro-schedule")
async def update_macro_schedule(
    p: MacroScheduleUpdate,
    principal: Principal = Depends(require_events_admin),
    s: AsyncSession = Depends(get_session),
):
    indicator = p.indicator.lower()
    r = await s.scalar(
        select(MacroSchedule).where(
            MacroSchedule.currency == p.currency, MacroSchedule.indicator == indicator
        )
    )
    if r is None:
        r = MacroSchedule(currency=p.currency, indicator=indicator, release_datetime=p.release_datetime)
        s.add(r)
    r.release_datetime = p.release_datetime
    await s.commit()
    return {
        "success": True,
        "currency": p.currency,
        "indicator": indicator,
        "release_datetime": p.release_datetime,
    }


@admin_router.get("/catalyst-events")
async def list_catalysts(
    principal: Principal = Depends(require_events_admin), s: AsyncSession = Depends(get_session)
):
    rows = (
        await s.scalars(
            select(CatalystEvent)
            .where(CatalystEvent.event_datetime >= datetime.now(UTC).isoformat())
            .order_by(CatalystEvent.event_datetime)
        )
    ).all()
    return {"events": rows}


@admin_router.post("/catalyst-events")
async def create_catalyst(
    p: CatalystEventInput,
    principal: Principal = Depends(require_events_admin),
    s: AsyncSession = Depends(get_session),
):
    r = CatalystEvent(
        currency=p.currency,
        event_type=p.event_type,
        title=p.title,
        impact="high",
        event_datetime=p.event_datetime,
    )
    s.add(r)
    await s.commit()
    await s.refresh(r)
    return {"success": True, "event": r}


@admin_router.patch("/catalyst-events/{event_id}")
async def update_catalyst(
    event_id: int,
    p: CatalystEventInput,
    principal: Principal = Depends(require_events_admin),
    s: AsyncSession = Depends(get_session),
):
    r = await s.get(CatalystEvent, event_id)
    if r is None:
        raise HTTPException(404, "Catalyst not found")
    r.currency = p.currency
    r.event_type = p.event_type
    r.title = p.title
    r.impact = "high"
    r.event_datetime = p.event_datetime
    await s.commit()
    return {"success": True, "event": r}


@admin_router.delete("/catalyst-events/{event_id}")
async def delete_catalyst(
    event_id: int,
    principal: Principal = Depends(require_events_admin),
    s: AsyncSession = Depends(get_session),
):
    r = await s.get(CatalystEvent, event_id)
    if r is None:
        raise HTTPException(404, "Catalyst not found")
    await s.delete(r)
    await s.commit()
    return {"success": True}


@admin_router.patch("/macro-schedule/{event_id}")
async def patch_macro_schedule(
    event_id: int,
    p: MacroScheduleUpdate,
    principal: Principal = Depends(require_events_admin),
    s: AsyncSession = Depends(get_session),
):
    r = await s.get(MacroSchedule, event_id)
    if r is None:
        raise HTTPException(404, "Macro schedule item not found")
    r.currency = p.currency
    r.indicator = p.indicator.lower()
    r.release_datetime = p.release_datetime
    await s.commit()
    return {"success": True, "event": r}


@admin_router.delete("/macro-schedule/{event_id}")
async def delete_macro_schedule(
    event_id: int,
    principal: Principal = Depends(require_events_admin),
    s: AsyncSession = Depends(get_session),
):
    r = await s.get(MacroSchedule, event_id)
    if r is None:
        raise HTTPException(404, "Macro schedule item not found")
    await s.delete(r)
    await s.commit()
    return {"success": True}


@admin_router.post("/news-feed")
async def add_news(
    p: NewsItemInput,
    principal: Principal = Depends(require_events_admin),
    s: AsyncSession = Depends(get_session),
):
    r = NewsItem(
        currency=p.currency, event_type=p.event_type, headline=p.headline.strip(), direction=p.direction
    )
    s.add(r)
    await s.commit()
    await s.refresh(r)
    return {"success": True, "news": r}
