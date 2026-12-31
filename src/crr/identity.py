"""Nazmak membership administration and revocable CRR browser sessions."""

import os
import secrets
from datetime import UTC, datetime, timedelta
from hashlib import sha256
from uuid import UUID, uuid4

from sqlalchemy import delete, select

from crr.models import Actor, APIKey, BrowserSession, Membership, Organization, OutboxEvent

COOKIE = "crr_ws"
CUSTOMER_COOKIE = "__Host-nazmak"
ROLES = ("operator", "reviewer")


def now():
    return datetime.now(UTC)


def active(db, org, actor):
    return db.scalar(
        select(Actor)
        .join(Organization)
        .where(
            Actor.id == actor,
            Actor.organization_id == org,
            Actor.active.is_(True),
            Organization.status == "ACTIVE",
        )
    )


def membership(db, issuer, subject):
    return db.scalar(
        select(Membership).where(
            Membership.issuer == issuer, Membership.subject == str(UUID(subject))
        )
    )


def manage(db, issuer, subject, org, actor, role, administrator):
    """Trusted local administration only. Never infer a grant from an email address."""
    subject = str(UUID(subject))
    admin = active(db, org, administrator)
    if not admin or admin.role != "ORG_ADMIN" or administrator == actor:
        raise ValueError("A separate active organization administrator is required")
    current = membership(db, issuer, subject)
    if current and (current.organization_id, current.actor_id) != (org, actor):
        raise ValueError("Identity already linked elsewhere")
    if role == "revoke":
        if not current:
            return
        db.execute(delete(BrowserSession).where(BrowserSession.binding == current.id))
        db.delete(current)
    else:
        if role not in ROLES or not active(db, org, actor):
            raise ValueError("Invalid role or actor")
        if current:
            if current.role == role:
                return
            raise ValueError("Revoke the previous grant before changing roles")
        if db.scalar(select(Membership).where(Membership.actor_id == actor)):
            raise ValueError("Actor already linked")
        db.add(
            Membership(
                id=uuid4().hex,
                issuer=issuer,
                subject=subject,
                organization_id=org,
                actor_id=actor,
                role=role,
            )
        )
    event = uuid4().hex
    db.add(
        OutboxEvent(
            id=event,
            event_type="NAZMAK_MEMBERSHIP_CHANGED",
            event_version=1,
            aggregate_type="nazmak_membership_change",
            aggregate_id=event,
            aggregate_version=1,
            organization_id=org,
            actor_id=administrator,
            occurred_at=now(),
            correlation_id=event,
            payload={"actor": actor, "action": role},
            provenance={"source": "local_admin"},
        )
    )


def cookie_name(request):
    return CUSTOMER_COOKIE if request.app.state.nazmak else COOKIE


def digest(request):
    return sha256(request.cookies.get(cookie_name(request), "").encode()).hexdigest()


def sign_out(request, db, response):
    db.execute(delete(BrowserSession).where(BrowserSession.digest == digest(request)))
    db.commit()
    response.delete_cookie(
        cookie_name(request),
        path="/",
        secure=bool(request.app.state.nazmak),
        httponly=True,
        samesite="lax",
    )
    response.headers["Cache-Control"] = "no-store"
    return response


def issue(request, db, response, binding, seconds=8 * 3600):
    token = secrets.token_urlsafe(32)
    at = now()
    db.execute(
        delete(BrowserSession).where(
            (BrowserSession.digest == digest(request)) | (BrowserSession.expires_at <= at)
        )
    )
    db.add(
        BrowserSession(
            digest=sha256(token.encode()).hexdigest(),
            binding=binding,
            expires_at=at + timedelta(seconds=seconds),
        )
    )
    db.commit()
    secure = (
        bool(request.app.state.nazmak)
        or request.url.scheme == "https"
        or os.getenv("CRR_COOKIE_SECURE", "").lower() in ("true", "1", "yes")
    )
    response.set_cookie(
        cookie_name(request),
        token,
        httponly=True,
        secure=secure,
        samesite="lax",
        path="/",
        max_age=seconds,
    )
    response.headers["Cache-Control"] = "no-store"
    return response


def principal(request, db):
    from crr.api import Principal
    from crr.recipient_api import REVIEW, WRITE
    from crr.security import key_is_usable

    if not request.cookies.get(cookie_name(request)):
        return None
    ticket = db.get(BrowserSession, digest(request))
    if not ticket or ticket.expires_at <= now():
        return None
    provider = request.app.state.nazmak
    if provider:
        member = db.get(Membership, ticket.binding)
        if not member or member.issuer != provider.url or member.role not in ROLES:
            return None
        org, actor = member.organization_id, member.actor_id
        scopes = (WRITE if member.role == "operator" else REVIEW) | {"demands:read"}
        if (
            provider.preview
            and member.role == "operator"
            and actor
            and actor == getattr(request.app.state, "sample_advisor_actor", "")
            and org == getattr(request.app.state, "catalogue_development_tenant", None)
            and (request.method, request.url.path)
            in {
                ("GET", "/workspace/paths"),
                ("POST", "/workspace/paths/draft"),
            }
        ):
            scopes |= {"intelligence:advise"}
    else:
        key = db.scalar(select(APIKey).where(APIKey.secret_hash == ticket.binding))
        if (
            not key
            or not key_is_usable(key)
            or not {"admin:*", "assessments:compute"}.intersection(key.scopes)
        ):
            return None
        org, actor, scopes = key.organization_id, key.actor_id, key.scopes
    return Principal(org, actor, list(scopes)) if active(db, org, actor) else None
