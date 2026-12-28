"""Bilingual, server-rendered Nazmak account pages."""

from html import escape
from urllib.parse import urlencode

from fastapi.responses import HTMLResponse


def page(
    provider,
    ar,
    target="",
    *,
    signup=False,
    email="",
    error="",
    status=200,
    account=None,
    mfa=False,
    reset=False,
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
        <a class="primary" href="/app/crr">{t("Open CRR", "فتح CRR")}</a>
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
        content = f"""<p>{t("Enter the code sent to", "أدخل الرمز المرسل إلى")}
        <bdi>{escape(email)}</bdi></p><form action="/auth/verify" method="post">{fields}
        <input type="hidden" name="email" value="{escape(email)}">
        <label>{t("Email code", "رمز البريد الإلكتروني")}
        <input name="code" inputmode="numeric" autocomplete="one-time-code"
          dir="ltr" pattern="[0-9]{{6,10}}" maxlength="10" required></label>
        <details><summary>{new_password}</summary>{password_field}</details>
        <button class="primary">{t("Continue", "متابعة")}</button></form>
        <a href="{path}?{query}">{t("Start again", "البدء من جديد")}</a>"""
    else:
        content = ""
        if provider.google:
            content = f"""<form action="/auth/google" method="post">{fields}
            <button>{t("Continue with Google", "المتابعة باستخدام Google")}</button></form>
            <p class="or">{t("or", "أو")}</p>"""
        prompt = t("Work email", "البريد الإلكتروني للعمل")
        go = t("Continue with email", "المتابعة بالبريد الإلكتروني")
        other = t("Sign in", "تسجيل الدخول") if signup else t("Create an account", "إنشاء حساب")
        link = "/login" if signup else "/signup"
        if not signup:
            password_title = t("Use a password", "استخدام كلمة المرور")
            password_hint = t(
                "Forgot it? Continue with email to reset it.",
                "نسيتها؟ تابع بالبريد الإلكتروني لتغييرها.",
            )
            alternate = f"""<details><summary>{password_title}</summary>
            <label>{t("Password", "كلمة المرور")}
            <input type="password" name="password" autocomplete="current-password"
            maxlength="128"></label><small>{password_hint}</small></details>"""
        else:
            alternate = ""
        content += f"""<form action="{path}" method="post">{fields}
        <label>{prompt}<input type="email" name="email" dir="ltr" autocomplete="email"
        placeholder="name@company.com" maxlength="254" required></label>
        {alternate}<button class="primary">{go}</button></form>
        <a href="{link}?{query}">{other}</a>"""
    if provider.demo and not account and not mfa and not email:
        demo = t("Explore CRR without signing in", "استكشف CRR دون تسجيل الدخول")
        watch = t("Watch the story", "شاهد القصة")
        content += f'<p class="explore"><a href="/crr/demo?ar={int(ar)}">{demo}</a> · '
        content += f'<a href="/?ar={int(ar)}">{watch}</a></p>'
    alerts = {
        "invalid": t("Check your details and try again.", "تحقق من بياناتك وحاول مرة أخرى."),
        "unavailable": t(
            "Sign-in is temporarily unavailable. Try again later.",
            "تسجيل الدخول غير متاح مؤقتًا. حاول لاحقًا.",
        ),
        "expired": t("Start again to get a new code.", "ابدأ من جديد للحصول على رمز جديد."),
    }
    alert = f'<p role="alert">{alerts[error]}</p>' if error in alerts else ""
    return HTMLResponse(
        f"""<!doctype html><html lang="{lang}" dir="{direction}"><head>
    <meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
    <title>{title} · Nazmak</title><style>
    *{{box-sizing:border-box}}body{{background:#f9f6ee;color:#112f30;margin:0;
    font:1rem/1.55 system-ui,sans-serif}}header,footer{{display:flex;align-items:center;
    justify-content:space-between;padding:1.5rem clamp(1rem,5vw,5rem)}}
    header b{{font-size:1.4rem;display:flex;gap:.5rem;align-items:center}}
    a{{color:#07554f;text-underline-offset:.2em}}
    .explore{{border-top:1px solid #cbd1c6;padding-top:1.1rem;margin-top:1.7rem}}
    .or{{display:flex;align-items:center;gap:.8rem}}
    .or:before,.or:after{{content:"";height:1px;flex:1;background:#cbd1c6}}
    body{{min-height:100svh;display:flex;flex-direction:column}}
    main{{width:100%;z-index:1}}.skyline{{width:100%;margin-top:auto;display:block}}
    @media(max-width:600px){{main{{margin-top:1rem!important}}}}

    main{{max-width:27rem;margin:clamp(1rem,8vh,6rem) auto;padding:1.25rem;overflow-wrap:anywhere}}
    h1{{font-size:clamp(1.8rem,5vw,2.35rem);line-height:1.25;margin:.35rem 0 1.75rem}}
    input,button,.primary{{display:block;font:inherit;padding:.8rem 1rem;border-radius:.65rem;
    width:100%;margin:.5rem 0 1rem;border:1px solid #869994;background:white;color:inherit}}
    button,.primary{{text-align:center;cursor:pointer;font-weight:600;text-decoration:none}}
    .primary{{background:#104c47;color:white;border-color:transparent}}
    .primary:hover{{background:#073934}}:focus-visible{{outline:3px solid #ae5229;
    outline-offset:3px}}.or{{text-align:center}}small,.or{{color:#475e60}}
    summary{{cursor:pointer}}details{{margin:1rem 0}}
    [role=alert]{{color:#953317}}</style></head><body>
    <header><b dir="ltr"><svg width="29" viewBox="0 0 42 36" fill="none" aria-hidden="true">
    <path d="M2 26 18 10h20M2 16 16 2h13M12 34l16-16h12" stroke="#c74717" stroke-width="5"/>
    </svg>Nazmak</b><a href="{toggle}" lang="{t("ar", "en")}">
    {t("العربية", "English")}</a></header>
    <main><small>CRR · {t("Synthetic workspace", "مساحة عمل تجريبية")}</small>
    <h1>{title}</h1>{alert}{content}</main>
    <svg class="skyline" aria-hidden="true" viewBox="0 0 1440 120" fill="none">
    <circle cx="1178" cy="62" r="47" fill="#ecc791"/>
    <path d="M0 55Q100 9 270 78T630 90T960 89T1270 63T1440 68V120H0Z" fill="#efdfc7"/>
    <path d="M0 71L95 52L280 97L470 82L730 110L900 85L1040 99L1330 62L1440 92V120H0Z"
    fill="#d8b892"/>
    <g fill="#416763"><path d="M0 120V72H63V48L113 72V48L163 72V48L213 72V120Z"/>
    <path d="M21 74L23 12H37L39 74M230 120V67Q250 50 270 67V120M278 120V67Q298 50 318 67V120"/>
    <path d="M1220 120V88L1285 62L1350 88V120M1362 120V53H1415V120"/></g>
    <path d="M16 88H189M1230 99H1332" stroke="#e7d4b5" stroke-width="7" stroke-dasharray="12 8"/>
    <path d="M0 117H1440M1080 117L1090 11L1100 117M1055 32H1198L1090 11L1055 32M1172 32V65"
    stroke="#173c3c" stroke-width="4"/>
    <path d="M1164 65H1180V77H1164Z" fill="#bd552c"/></svg>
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
