"""Nazmak account boundary. Mounted only in configured synthetic workspaces."""

import os
import re
from dataclasses import replace
from urllib.parse import urlencode

from fastapi import APIRouter, Request
from fastapi.responses import RedirectResponse, Response
from sqlalchemy import delete
from starlette.concurrency import run_in_threadpool

from crr import identity, invited
from crr.account_pages import page
from crr.factors import Challenges
from crr.intake import DIGITS
from crr.models import Actor, BrowserSession, Organization
from crr.nazmak import Denied, Unavailable

router = APIRouter(include_in_schema=False)
MFA = "__Host-nazmak-mfa"
FLOW = "__Host-nazmak-flow"
ROUTES = {
    "/login",
    "/signup",
    "/auth/verify",
    "/auth/google",
    "/auth/callback",
    "/logout",
    "/settings",
    "/app",
    "/app/crr",
}


def location(request, target, ar=False):
    from crr.workspace_api import _DESTINATIONS

    if invited.enabled(request) and target == "welcome":
        return f"/workspace?welcome=1&ar={int(ar)}"
    if invited.enabled(request) and invited.sample(target):
        return invited.PAGES["offer"] + "?" + urlencode({"sample": target})
    if invited.enabled(request) and invited.draft_url(target):
        return invited.draft_url(target)
    if invited.enabled(request) and target in invited.RETURNS:
        url = invited.RETURNS[target]
        if target in {"settings", "home", "reviews"}:
            return url + f"?ar={int(ar)}"
        if target == "tools" and ar:
            return url + "?lang=ar"
        return url
    if not target and ar:
        return "/workspace?ar=1"
    if getattr(request.app.state, "network_plans", {}):
        return _DESTINATIONS.get(target, "/workspace")
    return "/workspace"


def destination(values, preview=False):
    from crr.workspace_api import _DESTINATIONS

    ar = values.get("ar") == "1"
    target = values.get("destination", "")
    if values.get("start") in ("offer", "need"):
        target = values["start"]
    if values.get("network") == "1" or target in ("network_en", "network_ar"):
        target = "network_ar" if ar else "network_en"
    if preview and (
        target == "welcome"
        or target in invited.RETURNS
        or invited.draft_url(target)
        or invited.sample(target)
    ):
        return ar, target
    return ar, target if target in _DESTINATIONS else ""


def entry(request):
    if invited.enabled(request) and request.url.path == "/settings":
        return invited.login(request)
    ar, target = destination(request.query_params, invited.enabled(request))
    return RedirectResponse("/login?" + urlencode({"ar": int(ar), "destination": target}), 303)


def configure(app, provider):
    demo = bool(
        getattr(app.state, "catalogue_development_tenant", None)
        and app.state.catalogue_development_tenant
        == getattr(app.state, "verification_development_tenant", None)
    )
    preview = os.getenv("CRR_INVITED_PREVIEW", "0")
    if preview not in ("0", "1") or (preview == "1" and not provider):
        raise RuntimeError("Invited preview requires configured Nazmak accounts")
    app.state.nazmak = (
        replace(provider, demo=demo, preview=demo and preview == "1") if provider else None
    )
    if not provider:
        return
    # An administrator may designate one operator for the sample-only local advisor.
    # This setting is ignored outside the invited synthetic catalogue.
    app.state.sample_advisor_actor = (
        os.getenv("CRR_SAMPLE_ADVISOR_ACTOR", "") if app.state.nazmak.preview else ""
    )
    app.state.challenges = Challenges()
    app.include_router(router)

    @app.middleware("http")
    async def guard(request, call_next):
        path = request.url.path.rstrip("/")
        if path in ROUTES or path.startswith("/auth/") or path.startswith("/workspace"):
            if str(request.base_url).rstrip("/") != provider.origin or (
                request.method not in {"GET", "HEAD"}
                and request.headers.get("origin") != provider.origin
            ):
                return Response(status_code=403)
            if path == "/workspace/login":
                return entry(request) if request.method == "GET" else Response(status_code=404)
            if path == "/workspace/logout" and request.method == "GET":
                return RedirectResponse("/settings", 303)
            result = await call_next(request)
            result.headers["Cache-Control"] = "no-store"
            result.headers["Referrer-Policy"] = "same-origin"
            return result
        return await call_next(request)


@router.get("/crr")
@router.get("/crr/demo")
def story(request: Request, ar: bool = False):
    from fastapi.responses import HTMLResponse

    if not request.app.state.nazmak.demo:
        return Response(status_code=404)
    from crr.showcase import render

    return HTMLResponse(
        render(
            ar,
            accounts=True,
            demo=request.url.path == "/crr/demo",
            invited=invited.enabled(request),
        )
    )


@router.get("/login")
@router.get("/signup")
@router.get("/app")
@router.get("/app/crr")
@router.get("/settings")
def account(request: Request):
    provider = request.app.state.nazmak
    ar, target = destination(request.query_params, invited.enabled(request))
    if (
        provider.preview
        and "ar" not in request.query_params
        and request.cookies.get("crr_language") == "1"
    ):
        ar, target = destination(dict(request.query_params, ar="1"), True)
    with request.app.state.session_factory() as db:
        principal = identity.principal(request, db)
        if principal:
            if request.url.path == "/settings":
                actor = db.get(Actor, principal.actor_id)
                org = db.get(Organization, principal.organization_id)
                role = "reviewer" if "qualifications:review" in principal.scopes else "operator"
                response = page(provider, ar, account=(actor.name, org.name, role))
                if provider.preview and "ar" in request.query_params:
                    remember_language(response, ar, shared=provider.preview)
                return response
            response = RedirectResponse(location(request, target, ar), 303)
            if "ar" in request.query_params:
                remember_language(response, ar, shared=provider.preview)
            return response
    if provider.preview and request.url.path == "/settings":
        return RedirectResponse(f"/login?ar={int(ar)}&destination=settings", 303)
    if request.url.path not in ("/login", "/signup"):
        return entry(request)
    if provider.preview and request.url.path == "/signup" and not target:
        target = "welcome"
    return page(
        provider,
        ar,
        target,
        reset=provider.preview
        and request.url.path == "/login"
        and request.query_params.get("method") == "reset",
        signup=request.url.path == "/signup",
        password_mode=request.url.path == "/login"
        and request.query_params.get("method") == "password",
    )


def remember_language(response, ar, *, shared=False, max_age=None):
    # Retire the old path-specific preference so it cannot shadow the shared language.
    if shared:
        response.delete_cookie(
            "crr_language", path="/workspace", secure=True, httponly=True, samesite="lax"
        )
    response.set_cookie(
        "crr_language",
        str(int(ar)),
        path="/" if shared else "/workspace",
        secure=True,
        httponly=True,
        samesite="lax",
        max_age=max_age,
    )


def complete(request, result, ar, target, password="", factor_code=""):
    provider = request.app.state.nazmak
    flows = request.app.state.challenges
    if factor_code:
        subject, lifetime, token = flows.verify(provider, request.cookies.get(MFA, ""), factor_code)
    else:
        subject, lifetime, factor = provider.verified(result)
        token = result["access_token"]
        if factor:
            key = flows.begin(provider, subject, factor, token)
            response = page(provider, ar, target, mfa=True, reset=bool(password))
            response.set_cookie(
                MFA, key, secure=True, httponly=True, samesite="lax", max_age=180, path="/"
            )
            return response

    with request.app.state.session_factory() as db:
        member = identity.membership(db, provider.url, subject)
        if (
            not member
            or member.role not in identity.ROLES
            or not identity.active(db, member.organization_id, member.actor_id)
        ):
            return page(provider, ar, target, status=403, error="pending")
        if password:
            if not 12 <= len(password) <= 128:
                raise Denied
            provider.call("user", {"password": password}, bearer=token, method="PUT")
            db.execute(delete(BrowserSession).where(BrowserSession.binding == member.id))
        response = RedirectResponse(location(request, target, ar), 303)
        remember_language(response, ar, shared=provider.preview)
        return identity.issue(request, db, response, member.id, lifetime)


@router.post("/logout")
def logout(request: Request):
    with request.app.state.session_factory() as db:
        next_page = "/login"
        if invited.enabled(request) and request.query_params.get("recover") == "1":
            next_page += "?method=reset&destination=settings&ar=" + str(
                int(request.query_params.get("ar") == "1")
            )
        response = identity.sign_out(request, db, RedirectResponse(next_page, 303))
        for key in (MFA, FLOW):
            response.delete_cookie(key, path="/", secure=True, httponly=True, samesite="lax")
        return response


@router.post("/login")
@router.post("/signup")
@router.post("/auth/google")
@router.post("/auth/verify")
@router.post("/auth/factor")
async def authenticate(request: Request):
    from crr.workspace_api import _form

    provider = request.app.state.nazmak
    if (
        request.headers.get("content-type", "").partition(";")[0]
        != "application/x-www-form-urlencoded"
    ):
        return Response(status_code=415)
    try:
        form = await _form(request)
    except ValueError:
        return Response(status_code=400)
    ar, target = destination(form, provider.preview)
    path = request.url.path
    verify = path == "/auth/verify"
    # Preserve the form the visitor came from when re-rendering a code challenge.
    signup = path == "/signup" or (verify and form.get("intent") == "signup")
    password_mode = path == "/login" and bool(form.get("password"))
    if provider.preview and signup and not target:
        target = "welcome"
    reset = provider.preview and form.get("reset") == "1" and not signup and not password_mode
    if path == "/auth/google":
        if not provider.google:
            return Response(status_code=404)
        verifier, url = provider.authorize()
        response = RedirectResponse(url, 303)
        response.set_cookie(
            FLOW,
            f"{verifier}.{int(ar)}.{target}",
            secure=True,
            httponly=True,
            samesite="lax",
            max_age=300,
            path="/",
        )
        return response
    password = form.get("new_password", "")
    if provider.preview and form.get("translate") == "1":
        if path == "/auth/factor":
            return page(provider, not ar, target, mfa=True, reset=form.get("reset") == "1")
        if verify:
            address = form.get("email", "")[:254]
            return page(provider, not ar, target, signup=signup, reset=reset, email=address)
    if provider.preview and verify and (reset or password) and not 12 <= len(password) <= 128:
        return page(
            provider,
            ar,
            target,
            signup=signup,
            reset=reset,
            email=form.get("email", "")[:254],
            status=422,
            error="length",
        )
    if path == "/auth/factor":
        code = form.get("code", "").strip().translate(DIGITS)
        try:
            if not re.fullmatch("[0-9]{6}", code) or (reset and not 12 <= len(password) <= 128):
                raise Denied
            response = await run_in_threadpool(complete, request, None, ar, target, password, code)
        except Denied:
            response = page(provider, ar, target, reset=reset, status=401, error="expired")
        except Unavailable:
            response = page(provider, ar, target, reset=reset, status=503, error="unavailable")
        response.delete_cookie(MFA, path="/", secure=True, httponly=True, samesite="lax")
        return response
    email = form.get("email", "").strip()
    if len(email) > 254 or not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email):
        return page(
            provider,
            ar,
            target,
            signup=signup,
            reset=reset,
            password_mode=password_mode,
            address=email[:254],
            status=422,
            error="invalid",
        )
    try:
        if password_mode:
            result = await run_in_threadpool(
                provider.call,
                "token?grant_type=password",
                {"email": email, "password": form["password"]},
            )
            return await run_in_threadpool(complete, request, result, ar, target)
        if verify:
            code = form.get("code", "").strip().translate(DIGITS)
            if not re.fullmatch("[0-9]{6,10}", code):
                raise Denied
            result = await run_in_threadpool(
                provider.call, "verify", {"email": email, "token": code, "type": "email"}
            )
            return await run_in_threadpool(complete, request, result, ar, target, password)
        await run_in_threadpool(
            provider.call, "otp", {"email": email, "create_user": signup and not provider.preview}
        )
    except Denied:
        if verify:
            return page(
                provider,
                ar,
                target,
                signup=signup,
                reset=reset,
                email=email,
                status=401,
                error="invalid",
            )
        if password_mode:
            return page(
                provider, ar, target, password_mode=True, status=401, error="invalid", address=email
            )
        # Avoid disclosing registered addresses.
    except Unavailable:
        return page(
            provider,
            ar,
            target,
            signup=signup,
            reset=reset,
            email=email if verify else "",
            password_mode=password_mode,
            address=email[:254],
            status=503,
            error="unavailable",
        )
    return page(provider, ar, target, signup=signup, reset=reset, email=email)


@router.get("/auth/callback")
def callback(request: Request):
    provider = request.app.state.nazmak
    ar, target = False, ""
    try:
        parts = request.cookies.get(FLOW, "").split(".")
        code = request.query_params.get("code", "")
        if (
            not provider.google
            or len(parts) != 3
            or not re.fullmatch("[a-zA-Z0-9_-]{64}", parts[0])
        ):
            raise Denied
        ar, target = destination({"ar": parts[1], "destination": parts[2]}, provider.preview)
        if not code or len(code) > 1024:
            raise Denied
        result = provider.call(
            "token?grant_type=pkce", {"auth_code": code, "code_verifier": parts[0]}
        )
        response = complete(request, result, ar, target)
    except Denied:
        response = page(provider, ar, target, status=401, error="invalid")
    except Unavailable:
        response = page(provider, ar, target, status=503, error="unavailable")
    response.delete_cookie(FLOW, path="/", secure=True, httponly=True, samesite="lax")
    return response
