"""Bilingual, server-rendered Nazmak account pages."""

from functools import cache
from html import escape
from importlib.resources import files
from urllib.parse import urlencode

from fastapi.responses import HTMLResponse


@cache
def asset(name):
    return files("crr").joinpath(name).read_text("utf-8")


def page(
    provider,
    ar,
    target="",
    *,
    signup=False,
    email="",
    address="",
    error="",
    status=200,
    account=None,
    mfa=False,
    reset=False,
    password_mode=False,
):
    def t(en, arabic):
        return arabic if ar else en

    lang, direction = ("ar", "rtl") if ar else ("en", "ltr")
    path = "/settings" if account else "/signup" if signup else "/login"
    toggle = path + "?" + escape(urlencode({"ar": int(not ar), "destination": target}))
    query = escape(urlencode({"ar": int(ar), "destination": target}))
    title = t("Create your account", "إنشاء حساب") if signup else t("Welcome back", "مرحبًا بعودتك")
    fields = f"""<input type="hidden" name="destination" value="{escape(target)}">
    <input type="hidden" name="ar" value="{int(ar)}">"""
    new_password = t("Set or reset password", "تعيين كلمة المرور أو تغييرها")
    password_help = t("At least 12 characters", "١٢ حرفًا على الأقل")
    password_field = f"""<label>{new_password}
    <input type="password" name="new_password" autocomplete="new-password"
    minlength="12" maxlength="128" aria-describedby="minimum"></label>
    <small id="minimum">{password_help}</small>"""
    preview = provider.preview
    if preview and signup:
        title = t("Accept your invitation", "قبول الدعوة")
    if mfa:
        title = t("Authenticator code", "رمز تطبيق المصادقة")
        content = f"""<form action="/auth/factor" method="post">{fields}
        <label>{t("Enter six digits", "أدخل ستة أرقام")}
        <input name="code" dir="ltr" pattern="[0-9]{{6}}" autocomplete="one-time-code"
         inputmode="numeric" required></label>
        {password_field.replace("minlength=", "required minlength=") if reset else ""}
        <button class="primary">{t("Verify", "تحقق")}</button></form>"""
    elif account:
        title = t("Your account", "حسابك")
        actor, org, role = account
        label = t("Operator", "مشغّل") if role == "operator" else t("Reviewer", "مراجع")
        content = f"""<p><bdi>{escape(actor)}</bdi> · {label}</p><p><bdi>{escape(org)}</bdi></p>
        <a class="primary" href="/app/crr?ar={int(ar)}">{t("Open CRR", "فتح CRR")}</a>
        <form action="/logout" method="post">
        <button>{t("Sign out", "تسجيل الخروج")}</button></form>"""
    elif error == "pending":
        title = t("Workspace access pending", "بانتظار صلاحية الدخول")
        content = t(
            "Your account is verified. Ask your organization administrator for CRR access.",
            "تم التحقق من حسابك. اطلب من مسؤول مؤسستك منحك صلاحية الدخول إلى CRR.",
        )
        content += (
            f'<p><a href="/login?{query}">{t("Use another account", "استخدام حساب آخر")}</a></p>'
        )
    elif email:
        title = t("Check your email", "تحقق من بريدك")
        intent = "signup" if signup else "login"
        hidden = f'<input type="hidden" name="email" value="{escape(email)}">'
        content = f"""<p>{t("Enter the code sent to", "أدخل الرمز المرسل إلى")}
        <bdi>{escape(email)}</bdi></p><form action="/auth/verify" method="post">{fields}
        {hidden}<input type="hidden" name="intent" value="{intent}">
        <label>{t("Email code", "رمز البريد الإلكتروني")}
        <input name="code" inputmode="numeric" autocomplete="one-time-code"
          dir="ltr" pattern="[0-9]{{6,10}}" maxlength="10" required></label>
        <details><summary>{new_password}</summary>{password_field}</details>
        <button class="primary">{t("Verify email", "تأكيد البريد الإلكتروني")}</button></form>
        <div class="pair"><a href="{path}?{query}">{t("Change email", "تغيير البريد")}</a>
        <form action="{path}" method="post">{fields}{hidden}
        <button class="text">{t("Resend code", "إعادة إرسال الرمز")}</button></form></div>"""
    else:
        sign_in = t("Sign in", "تسجيل الدخول")
        sign_up = t("Join by invite", "قبول الدعوة") if preview else t("Sign up", "إنشاء حساب")
        current = 'aria-current="page"'
        content = f"""<nav aria-label="{t("Nazmak account", "حساب نظمك")}">
        <a href="/login?{query}" {"" if signup else current}>{sign_in}</a>
        <a href="/signup?{query}" {current if signup else ""}>{sign_up}</a></nav>"""
        if preview:
            hint = t(
                "Use the work email your organization invited.",
                "استخدم بريد العمل الذي تلقّيت عليه الدعوة.",
            )
            content += f'<p class="help">{hint}</p>'
        if provider.google and not password_mode:
            content += f"""<form action="/auth/google" method="post">{fields}
            <button><svg aria-hidden="true" viewBox="0 0 20 20" width="19" height="19">
            <path d="M10 2a8 8 0 1 0 0 16c4.5 0 8-3 8-8h-8" fill="none"
            stroke="currentColor" stroke-width="3"/><path d="M10 2q3 0 5.4 2"
            stroke="currentColor" stroke-width="3" fill="none"/></svg>
            {t("Continue with Google", "المتابعة باستخدام Google")}</button></form>
            <p class="or">{t("or", "أو")}</p>"""
        prompt = t("Work email", "البريد الإلكتروني للعمل")
        go = t("Email me a code", "أرسل لي رمزًا") if not password_mode else sign_in
        password = ""
        if signup:
            help_text = t(
                "Verify your email first. Your organization grants workspace access.",
                "أكّد بريدك الإلكتروني أولًا. تمنحك مؤسستك صلاحية دخول مساحة العمل.",
            )
            if preview:
                help_text = t(
                    "Need an invitation? Ask your organization’s administrator.",
                    "لطلب دعوة تواصل مع مسؤول مؤسستك.",
                )
            alternate = f'<p class="help">{help_text}</p>'
        elif password_mode:
            password = f"""<label>{t("Password", "كلمة المرور")}
            <input type="password" name="password" autocomplete="current-password"
            maxlength="128" required></label>"""
            hint = t(
                "Forgot your password? Use an email code", "نسيت كلمة المرور؟ استخدم رمز البريد"
            )
            alternate = f'<a href="/login?{query}">{hint}</a>'
        else:
            hint = t("Sign in with a password", "الدخول بكلمة المرور")
            alternate = f'<a href="/login?{query}&amp;method=password">{hint}</a>'
        content += f"""<form action="{path}" method="post">{fields}
        <label>{prompt}<input type="email" name="email" dir="ltr" autocomplete="email"
        value="{escape(address)}" placeholder="name@company.com" maxlength="254" required></label>
        {password}<button class="primary">{go}</button></form>
        <div class="pair">{alternate}</div>"""
    if provider.demo and not account and not mfa and not email:
        demo = t("Explore CRR without signing in", "استكشف CRR دون تسجيل الدخول")
        content += f'<p class="explore"><a href="/crr/demo?ar={int(ar)}">{demo} ↗</a></p>'
    alerts = {
        "length": t(
            "Use 12 to 128 characters for your password.", "استخدم من 12 إلى 128 حرفًا لكلمة المرور."
        ),
        "invalid": t("Check your details and try again.", "تحقق من بياناتك وحاول مرة أخرى."),
        "unavailable": t(
            "Sign-in is temporarily unavailable. Try again later.",
            "تسجيل الدخول غير متاح مؤقتًا. حاول لاحقًا.",
        ),
        "expired": t("Start again to get a new code.", "ابدأ من جديد للحصول على رمز جديد."),
    }
    if password_mode:
        toggle += "&amp;method=password"
    language = f'<a href="{toggle}" lang="{t("ar", "en")}">{t("العربية", "English")}</a>'
    if mfa or email:
        language = f'<a href="{path}?{query}">{t("Start again", "البدء من جديد")}</a>'
    if preview and (mfa or email):
        intent = "signup" if signup else "login"
        endpoint = "/auth/factor" if mfa else "/auth/verify"
        content += (
            f'<p><a href="{path}?{query}">{t("Start again", "البدء من جديد")}</a></p>'
            if mfa
            else ""
        )
        language = f"""<form action="{endpoint}" method="post">{fields}
        <input type="hidden" name="translate" value="1">
        <input type="hidden" name="intent" value="{intent}">
        <input type="hidden" name="email" value="{escape(email)}">
        <input type="hidden" name="reset" value="{int(reset)}">
        <button class="text" lang="{t("ar", "en")}">{t("العربية", "English")}</button></form>"""
    brand = "<b>CRR</b>"
    if provider.demo:
        brand = f'<a href="/?ar={int(ar)}"><b>CRR</b> · {t("Back to story", "العودة للقصة")}</a>'
    alert = f'<p role="alert">{alerts[error]}</p>' if error in alerts else ""
    context = ""
    if preview:
        if target.startswith("road-") and error != "pending":
            label = t("Continue to the concrete case", "متابعة حالة الخرسانة")
            context = f'<p class="trail">{label}</p>'
        if email and error == "invalid":
            alert = t(
                "That code didn’t work. Check it or request another.",
                "تعذّر التحقّق من الرمز. راجعه أو اطلب رمزًا آخر.",
            )
            alert = f'<p role="alert">{alert}</p>'
    styles = asset("account.css")
    if preview:
        styles += asset("experience.css") + asset("invitation.css")
    return HTMLResponse(
        f"""<!doctype html><html lang="{lang}" dir="{direction}"><head>
    <meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
    <title>{title} · Nazmak</title><style>{styles}</style></head><body>
    <header><b dir="ltr"><svg width="29" viewBox="0 0 42 36" fill="none" aria-hidden="true">
    <path d="M2 26 18 10h20M2 16 16 2h13M12 34l16-16h12" stroke="#c74717" stroke-width="5"/>
    </svg>Nazmak</b>{language}</header>
    <aside aria-hidden="true"><p>{t("Your waste.", "مخلّفاتك.")}
    <em>{t("Their raw material.", "موادّهم الخام.")}</em></p>
    <div class="view"><svg class="route" viewBox="0 0 600 300" fill="none">
    <defs><path id="line" d="M-10 200Q80 58 282 166 T620 102"/></defs>
    <use href="#line" stroke="#fffae7" stroke-width="2"/>
    <use class="spark" href="#line" stroke="#bc5328" stroke-width="4" stroke-linecap="round"/>
    </svg>{asset("horizon.svg")}</div></aside>
    <main><small>{brand} · {t("Synthetic workspace", "مساحة عمل تجريبية")}</small>
    <h1>{title}</h1>{context}{alert}{content}</main>
</body></html>""",
        status_code=status,
        headers={
            "Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'; "
            "form-action 'self' https://*.supabase.co https://accounts.google.com; "
            "base-uri 'none'; frame-ancestors 'none'",
            "Cache-Control": "no-store",
            "Referrer-Policy": "same-origin",
        },
    )
