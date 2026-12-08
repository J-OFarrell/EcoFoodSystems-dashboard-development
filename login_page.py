"""Session-based login page (replaces the browser's BasicAuth pop-up).

Same credentials as before (DASH_USERNAME / DASH_PASSWORD). After a correct
sign-in the Flask session cookie marks the browser as logged in; every other
request (pages and Dash callbacks) is blocked until then.

Set SECRET_KEY in the environment so sessions survive restarts, and
SESSION_COOKIE_SECURE=1 on HTTPS deployments.
"""
import hmac
import os
import time
from datetime import timedelta
from urllib.parse import urlparse

from flask import redirect, render_template_string, request, session

# Paths reachable without signing in: the login page itself, health checks,
# and only the static files the login page needs.
_PUBLIC_PATHS = ("/login", "/logout", "/healthz", "/favicon.ico")
_PUBLIC_PREFIXES = ("/assets/logos/", "/assets/photos/login/", "/assets/favicon.ico")


def _safe_next(target):
    """Only allow redirects back into this site (no open redirects)."""
    if not target:
        return "/"
    parsed = urlparse(target)
    if (parsed.scheme or parsed.netloc or "\\" in target
            or not target.startswith("/") or target.startswith("//")):
        return "/"
    return target


def setup_login(server, username, password):
    server.config.update(
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.environ.get("SESSION_COOKIE_SECURE") == "1",
        PERMANENT_SESSION_LIFETIME=timedelta(hours=12),
    )

    @server.before_request
    def _require_login():
        path = request.path
        if path in _PUBLIC_PATHS or path.startswith(_PUBLIC_PREFIXES):
            return None
        if session.get("efs_user"):
            return None
        # Dash API calls get a plain 401; browser page loads go to the form.
        if path.startswith(("/_dash-", "/_reload-hash", "/_favicon")):
            return ("Not signed in", 401)
        return redirect("/login?next=" + request.full_path.rstrip("?"))

    @server.route("/login", methods=["GET", "POST"])
    def login():
        error = None
        next_url = _safe_next(request.values.get("next"))
        if request.method == "POST":
            user = request.form.get("username", "")
            pw = request.form.get("password", "")
            ok_user = hmac.compare_digest(user.encode(), username.encode())
            ok_pw = hmac.compare_digest(pw.encode(), password.encode())
            if ok_user and ok_pw:
                session.clear()
                session.permanent = True
                session["efs_user"] = user
                return redirect(next_url)
            time.sleep(1)  # slow down password guessing
            error = "Incorrect username or password."
        if session.get("efs_user"):
            return redirect(next_url)
        return render_template_string(LOGIN_TEMPLATE, error=error, next_url=next_url)

    @server.route("/logout")
    def logout():
        session.clear()
        return redirect("/login")


LOGIN_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Sign in · Food Systems Dashboard</title>
<link rel="icon" href="/assets/favicon.ico">
<style>
  /* Palette: Warm Ivory #F3EEE8, Deep Teal Green #17645F, Coral Orange #FF6845.
     Coral is darkened for the button (#D94F2B) so white text passes WCAG AA. */
  :root {
    --ivory: #F3EEE8; --teal: #17645F; --teal-dark: #0F4A46;
    --coral: #FF6845; --coral-btn: #D94F2B; --coral-btn-dark: #BF4122;
    --ink: #1C2B2A; --muted: #5E6B69; --line: #DDD5CB; --error: #B42318;
  }
  * { box-sizing: border-box; margin: 0; }
  html, body { height: 100%; }
  body {
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Inter, Roboto, "Helvetica Neue", Arial, sans-serif;
    color: var(--ink); background: var(--ivory);
    display: grid; grid-template-columns: 1.15fr 1fr; min-height: 100vh;
    -webkit-font-smoothing: antialiased;
  }
  .hero {
    position: relative; overflow: hidden;
    background: var(--teal-dark) url('/assets/photos/login/login_1_rice.jpg') center / cover no-repeat;
    display: flex; flex-direction: column; justify-content: flex-end;
    padding: 56px; color: #fff;
  }
  /* Slideshow: 3 photos, 8 s each; each fades in, slowly zooms, fades out. */
  .slide {
    position: absolute; inset: 0; opacity: 0;
    background: center / cover no-repeat;
    animation: slide 24s ease-in-out infinite;
  }
  .slide:nth-child(1) { background-image: url('/assets/photos/login/login_1_rice.jpg'); animation-delay: -1.2s; }
  .slide:nth-child(2) { background-image: url('/assets/photos/login/login_2_periurban.jpg'); animation-delay: 6.8s; }
  .slide:nth-child(3) { background-image: url('/assets/photos/login/login_3_vendor.jpg'); animation-delay: 14.8s; }
  @keyframes slide {
    0%   { opacity: 0; transform: scale(1.02); }
    5%   { opacity: 1; }
    33%  { opacity: 1; }
    42%  { opacity: 0; transform: scale(1.12); }
    100% { opacity: 0; transform: scale(1.12); }
  }
  @media (prefers-reduced-motion: reduce) {
    .slide { animation: none; }
    .slide:nth-child(1) { opacity: 1; }
  }
  .hero::before {
    content: ""; position: absolute; inset: 0; z-index: 1;
    background: linear-gradient(180deg, rgba(15,74,70,0.05) 30%, rgba(15,74,70,0.88) 100%);
  }
  .hero > *:not(.slides) { position: relative; z-index: 2; }
  .slides { position: absolute; inset: 0; z-index: 0; }
  .eyebrow {
    font-size: 13px; font-weight: 600; letter-spacing: 0.14em; text-transform: uppercase;
    color: var(--ivory); margin-bottom: 16px;
    display: flex; align-items: center; gap: 12px;
    text-shadow: 0 1px 8px rgba(0,0,0,0.45);
  }
  /* Short coral bar before the label: keeps the accent without coral text on the photo. */
  .eyebrow::before {
    content: ""; width: 28px; height: 3px; border-radius: 2px; background: var(--coral);
  }
  .hero h1 {
    font-size: clamp(34px, 4.2vw, 60px); line-height: 1.04; font-weight: 700;
    letter-spacing: -0.025em; max-width: 13ch;
  }
  .hero p { margin-top: 18px; font-size: 18px; line-height: 1.5; max-width: 40ch; opacity: 0.9; }
  .cities { display: flex; gap: 10px; margin-top: 28px; }
  .cities span {
    font-size: 13px; font-weight: 600; padding: 7px 14px; border-radius: 999px;
    background: rgba(255,255,255,0.16); border: 1px solid rgba(255,255,255,0.35);
    backdrop-filter: blur(8px); -webkit-backdrop-filter: blur(8px);
  }
  .panel { display: flex; flex-direction: column; justify-content: center; padding: 56px; }
  .form-wrap { width: 100%; max-width: 380px; margin: 0 auto; }
  .logo { height: 44px; margin-bottom: 40px; }
  h2 { font-size: 32px; font-weight: 700; letter-spacing: -0.02em; color: var(--teal); }
  .sub { color: var(--muted); font-size: 16px; margin: 8px 0 32px; }
  label { display: block; font-size: 14px; font-weight: 600; margin-bottom: 8px; }
  .field { margin-bottom: 20px; }
  input[type=text], input[type=password] {
    width: 100%; height: 50px; padding: 0 16px; font-size: 16px; color: var(--ink);
    border: 1px solid var(--line); border-radius: 12px; background: #fff;
    transition: border-color .15s, box-shadow .15s;
  }
  input:focus {
    outline: none; border-color: var(--teal);
    box-shadow: 0 0 0 4px rgba(23,100,95,0.16);
  }
  .pw { position: relative; }
  .pw input { padding-right: 70px; }
  .toggle {
    position: absolute; right: 8px; top: 50%; transform: translateY(-50%);
    border: 0; background: none; color: var(--muted); font-size: 13px; font-weight: 600;
    padding: 8px 10px; border-radius: 8px; cursor: pointer;
  }
  .toggle:hover { color: var(--teal); background: var(--ivory); }
  .error {
    display: flex; gap: 10px; align-items: center;
    background: #fef3f2; color: var(--error); border: 1px solid #fecdca;
    border-radius: 12px; padding: 12px 14px; font-size: 14px; margin-bottom: 20px;
  }
  button.submit {
    width: 100%; height: 52px; margin-top: 8px; border: 0; border-radius: 999px;
    background: var(--coral-btn); color: #fff; font-size: 16px; font-weight: 600; cursor: pointer;
    box-shadow: 0 6px 18px rgba(217,79,43,0.25);
    transition: background .15s, transform .1s;
  }
  button.submit:hover { background: var(--coral-btn-dark); }
  button.submit:focus-visible { outline: 3px solid var(--teal); outline-offset: 3px; }
  button.submit:active { transform: scale(0.99); }
  .help { color: var(--muted); font-size: 14px; margin-top: 24px; line-height: 1.5; }
  .partners {
    display: flex; flex-wrap: wrap; gap: 22px; align-items: center;
    margin-top: 48px; padding-top: 24px; border-top: 1px solid var(--line);
  }
  .partners img { height: 26px; opacity: 0.75; filter: grayscale(100%); transition: opacity .2s, filter .2s; }
  .partners img:hover { opacity: 1; filter: none; }
  @media (max-width: 860px) {
    body { grid-template-columns: 1fr; }
    .hero { min-height: 260px; padding: 32px; }
    .hero p, .cities { display: none; }
    .panel { padding: 36px 24px 48px; }
  }
</style>
</head>
<body>
  <section class="hero" aria-hidden="true">
    <div class="slides"><div class="slide"></div><div class="slide"></div><div class="slide"></div></div>
    <div class="eyebrow">EcoFoodSystems</div>
    <h1>Food systems data, in one place.</h1>
    <p>Indicators on supply chains, food environments, diets and the environment, to support decisions in city regions.</p>
    <div class="cities"><span>Hanoi</span><span>Addis Ababa</span></div>
  </section>

  <main class="panel">
    <div class="form-wrap">
      <img class="logo" src="/assets/logos/EcoFoodSystems.svg" alt="EcoFoodSystems">
      <h2>Sign in</h2>
      <p class="sub">Welcome back. Enter your details to open the dashboard.</p>

      {% if error %}<div class="error" role="alert">{{ error }}</div>{% endif %}

      <form method="post" action="/login" autocomplete="on">
        <input type="hidden" name="next" value="{{ next_url }}">
        <div class="field">
          <label for="username">Username</label>
          <input id="username" name="username" type="text" autocomplete="username" required autofocus>
        </div>
        <div class="field">
          <label for="password">Password</label>
          <div class="pw">
            <input id="password" name="password" type="password" autocomplete="current-password" required>
            <button type="button" class="toggle" onclick="var p=document.getElementById('password');var s=p.type==='password';p.type=s?'text':'password';this.textContent=s?'Hide':'Show';">Show</button>
          </div>
        </div>
        <button class="submit" type="submit">Sign in</button>
      </form>

      <p class="help">Don't have access? Contact the EcoFoodSystems team at the University of Galway.</p>

      <div class="partners">
        <img src="/assets/logos/DeSIRA.png" alt="DeSIRA">
        <img src="/assets/logos/IFAD.png" alt="IFAD">
        <img src="/assets/logos/Rikolto.png" alt="Rikolto">
        <img src="/assets/logos/WUR.png" alt="WUR">
        <img src="/assets/logos/RyanInstitute.png" alt="Ryan Institute">
      </div>
    </div>
  </main>
</body>
</html>
"""
