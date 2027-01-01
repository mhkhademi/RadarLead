"""Server-side password gate with HMAC-signed HttpOnly session cookies.

Protects both the SPA frontend and every /api/* endpoint strictly on the server
so it cannot be bypassed via browser DevTools / Inspect Element.
"""
from __future__ import annotations

import hashlib
import hmac
import os
import time
from fastapi import Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse

SESSION_COOKIE_NAME = "rl_session"
SESSION_TTL_SEC = 7 * 24 * 3600  # 7 days

PUBLIC_PATHS = frozenset({"/login", "/api/auth/login", "/api/auth/logout", "/api/health", "/favicon.svg"})


def get_app_password() -> str:
    return os.getenv("APP_PASSWORD", "").strip()


def is_auth_enabled() -> bool:
    return bool(get_app_password())


def _signing_key(password: str) -> bytes:
    extra = os.getenv("APP_SESSION_SECRET", "radar-lead-session-v1")
    return hashlib.sha256(f"{password}:{extra}".encode("utf-8")).digest()


def verify_password(candidate: str) -> bool:
    expected = get_app_password()
    if not expected:
        return True
    if not candidate:
        return False
    return hmac.compare_digest(candidate.encode("utf-8"), expected.encode("utf-8"))


def create_session_token() -> str:
    password = get_app_password()
    exp = int(time.time()) + SESSION_TTL_SEC
    payload = str(exp)
    sig = hmac.new(_signing_key(password), payload.encode("ascii"), hashlib.sha256).hexdigest()
    return f"{payload}.{sig}"


def is_valid_session_token(token: str | None) -> bool:
    password = get_app_password()
    if not password:
        return True
    if not token or "." not in token:
        return False
    payload, sig = token.split(".", 1)
    if not payload.isdigit():
        return False
    exp = int(payload)
    if exp < int(time.time()):
        return False
    expected_sig = hmac.new(_signing_key(password), payload.encode("ascii"), hashlib.sha256).hexdigest()
    return hmac.compare_digest(sig, expected_sig)


def is_request_authenticated(request: Request) -> bool:
    if not is_auth_enabled():
        return True
    return is_valid_session_token(request.cookies.get(SESSION_COOKIE_NAME))


def set_session_cookie(response, request: Request) -> None:
    proto = request.headers.get("x-forwarded-proto", request.url.scheme).lower()
    is_https = proto == "https"
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=create_session_token(),
        max_age=SESSION_TTL_SEC,
        httponly=True,
        samesite="lax",
        secure=is_https,
        path="/",
    )


def clear_session_cookie(response) -> None:
    response.delete_cookie(key=SESSION_COOKIE_NAME, path="/")


def unauthorized_response(request: Request):
    path = request.url.path
    if path.startswith("/api/"):
        return JSONResponse(
            status_code=401,
            content={"detail": "لطفاً ابتدا وارد سامانه شوید."},
        )
    return RedirectResponse(url="/login", status_code=303)


def render_login_page(error: str = "") -> HTMLResponse:
    error_html = (
        f'<div class="err">{error}</div>'
        if error
        else ""
    )
    html = f"""<!doctype html>
<html lang="fa" dir="rtl">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>ورود | رادار لید</title>
  <link rel="icon" type="image/svg+xml" href="/favicon.svg" />
  <link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/mahdimashayekhi-dev/IRANSansX-Font@main/IRANSansX.css" />
  <link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/rastikerdar/vazirmatn@v33.003/Vazirmatn-font-face.css" />
  <style>
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      min-height: 100vh;
      display: flex;
      align-items: center;
      justify-content: center;
      font-family: "IRANSansX", "Vazirmatn", Tahoma, system-ui, sans-serif;
      background: radial-gradient(circle at top right, #1e1b4b, #020617 65%);
      color: #f8fafc;
      padding: 16px;
    }}
    .card {{
      width: 100%;
      max-width: 390px;
      background: rgba(15, 23, 42, 0.84);
      border: 1px solid rgba(99, 102, 241, 0.35);
      border-radius: 24px;
      padding: 32px 28px;
      box-shadow: 0 24px 60px rgba(0, 0, 0, 0.55);
      backdrop-filter: blur(12px);
    }}
    .badge {{
      display: inline-block;
      font-size: 12px;
      font-weight: 700;
      color: #a5b4fc;
      background: rgba(99, 102, 241, 0.14);
      border: 1px solid rgba(99, 102, 241, 0.3);
      padding: 4px 12px;
      border-radius: 999px;
      margin-bottom: 14px;
    }}
    h1 {{ margin: 0 0 8px; font-size: 22px; font-weight: 800; }}
    p {{ margin: 0 0 22px; font-size: 13px; color: #94a3b8; line-height: 1.7; }}
    label {{ display: block; font-size: 12px; color: #cbd5e1; margin-bottom: 6px; font-weight: 600; }}
    .pw-wrap {{
      position: relative;
      margin-bottom: 16px;
    }}
    input[type="password"], input[type="text"] {{
      width: 100%;
      padding: 12px 14px 12px 44px;
      border-radius: 12px;
      border: 1px solid #334155;
      background: #020617;
      color: #fff;
      font-family: inherit;
      font-size: 14px;
      outline: none;
      direction: ltr;
      text-align: left;
    }}
    input[type="password"]:focus, input[type="text"]:focus {{
      border-color: #6366f1;
      box-shadow: 0 0 0 3px rgba(99, 102, 241, 0.22);
    }}
    .eye-btn {{
      position: absolute;
      left: 8px;
      top: 50%;
      transform: translateY(-50%);
      width: 32px;
      height: 32px;
      padding: 0;
      display: flex;
      align-items: center;
      justify-content: center;
      background: transparent;
      border: 0;
      border-radius: 8px;
      color: #94a3b8;
      cursor: pointer;
    }}
    .eye-btn:hover {{ color: #e2e8f0; background: rgba(148, 163, 184, 0.12); }}
    .submit-btn {{
      width: 100%;
      padding: 12px;
      border: 0;
      border-radius: 12px;
      background: linear-gradient(270deg, #4f46e5, #7c3aed);
      color: #fff;
      font-family: inherit;
      font-size: 14px;
      font-weight: 700;
      cursor: pointer;
    }}
    .submit-btn:hover {{ filter: brightness(1.08); }}
    .err {{
      background: rgba(244, 63, 94, 0.14);
      border: 1px solid rgba(244, 63, 94, 0.4);
      color: #fda4af;
      font-size: 12px;
      padding: 10px 12px;
      border-radius: 10px;
      margin-bottom: 14px;
    }}
  </style>
</head>
<body>
  <form class="card" method="post" action="/api/auth/login">
    <span class="badge">🎯 رادار لید</span>
    <h1>ورود به سامانه</h1>
    <p>این سامانه محافظت شده است. برای دسترسی، رمز عبور را وارد کنید.</p>
    {error_html}
    <label for="password">رمز عبور</label>
    <div class="pw-wrap">
      <input id="password" name="password" type="password" autocomplete="current-password" required autofocus placeholder="••••••••" />
      <button type="button" class="eye-btn" id="togglePw" aria-label="نمایش یا مخفی کردن رمز عبور">
        <svg id="eyeOpen" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
          <path d="M2.062 12.348a1 1 0 0 1 0-.696 10.75 10.75 0 0 1 19.876 0 1 1 0 0 1 0 .696 10.75 10.75 0 0 1-19.876 0"/>
          <circle cx="12" cy="12" r="3"/>
        </svg>
        <svg id="eyeOff" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="display:none">
          <path d="M10.733 5.076a10.744 10.744 0 0 1 11.205 6.575 1 1 0 0 1 0 .696 10.747 10.747 0 0 1-1.444 2.49"/>
          <path d="M14.084 14.158a3 3 0 0 1-4.242-4.242"/>
          <path d="M17.479 17.499a10.75 10.75 0 0 1-15.417-5.151 1 1 0 0 1 0-.696 10.75 10.75 0 0 1 4.446-5.143"/>
          <path d="m2 2 20 20"/>
        </svg>
      </button>
    </div>
    <button class="submit-btn" type="submit">ورود</button>
  </form>
  <script>
    const pw = document.getElementById('password');
    const btn = document.getElementById('togglePw');
    const eyeOpen = document.getElementById('eyeOpen');
    const eyeOff = document.getElementById('eyeOff');
    btn.addEventListener('click', () => {{
      const show = pw.type === 'password';
      pw.type = show ? 'text' : 'password';
      eyeOpen.style.display = show ? 'none' : 'block';
      eyeOff.style.display = show ? 'block' : 'none';
      pw.focus();
    }});
  </script>
</body>
</html>"""
    return HTMLResponse(content=html, status_code=401 if error else 200)
