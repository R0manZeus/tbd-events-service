"""Authoritative Events access checks through the Identity service."""

import asyncio
import time
from dataclasses import dataclass

import httpx
from fastapi import Depends, Header, HTTPException, status

from app.core.auth import Principal, get_current_user
from app.core.config import Settings, get_settings

ENTITLEMENT_CACHE_TTL = 60.0
IDENTITY_TIMEOUT = 5.0


@dataclass(frozen=True)
class Entitlements:
    plan: str
    is_admin: bool

    @property
    def is_free(self) -> bool:
        return self.plan == "free" and not self.is_admin


_entitlement_cache: dict[str, tuple[float, Entitlements]] = {}
_entitlement_lock = asyncio.Lock()


async def _fetch_entitlements(
    subject: str,
    token: str,
    settings: Settings,
) -> Entitlements:
    cached = _entitlement_cache.get(subject)
    if cached and cached[0] > time.monotonic():
        return cached[1]

    async with _entitlement_lock:
        cached = _entitlement_cache.get(subject)
        if cached and cached[0] > time.monotonic():
            return cached[1]

        url = f"{settings.identity_service_url.rstrip('/')}/api/v1/internal/entitlements/me"

        try:
            async with httpx.AsyncClient(timeout=IDENTITY_TIMEOUT) as client:
                response = await client.get(
                    url,
                    headers={"Authorization": f"Bearer {token}"},
                )

            if response.status_code in (401, 403):
                raise HTTPException(
                    status_code=response.status_code,
                    detail="Identity authorization failed",
                )

            response.raise_for_status()
            payload = response.json()

            if not isinstance(payload, dict):
                raise ValueError("Invalid Identity entitlement response")

            if payload.get("user_id") != subject:
                raise ValueError("Identity subject mismatch")

            plan = payload.get("plan")
            is_admin = payload.get("is_admin")

            if not isinstance(plan, str) or not isinstance(is_admin, bool):
                raise ValueError("Invalid Identity entitlement fields")

            entitlements = Entitlements(
                plan=plan,
                is_admin=is_admin,
            )

        except HTTPException:
            raise
        except (httpx.HTTPError, ValueError, TypeError) as exc:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Unable to verify account entitlements",
            ) from exc

        _entitlement_cache[subject] = (
            time.monotonic() + ENTITLEMENT_CACHE_TTL,
            entitlements,
        )
        return entitlements


async def get_identity_entitlements(
    principal: Principal = Depends(get_current_user),
    authorization: str | None = Header(default=None),
    settings: Settings = Depends(get_settings),
) -> Entitlements:
    if not settings.auth_enabled and settings.app_env in {"development", "test"}:
        return Entitlements(
            plan="pro",
            is_admin=True,
        )

    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Bearer token required",
        )

    token = authorization.removeprefix("Bearer ").strip()
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Bearer token required",
        )

    return await _fetch_entitlements(principal.subject, token, settings)


async def require_events_admin(
    principal: Principal = Depends(get_current_user),
    entitlements: Entitlements = Depends(get_identity_entitlements),
) -> Principal:
    if not entitlements.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required",
        )
    return principal
