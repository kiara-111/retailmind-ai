"""Sign in with name and email, confirmed by a six digit code sent by email.
After that a signed token keeps the person signed in on this device for 30 days (also across reloads,
e.g. when switching between light and dark mode). The team access code still works as a fallback.

The token is stored in the browser (localStorage plus a cookie). Streamlit Community Cloud strips app
cookies from the request the server sees, so after a reload a small browser component reads the token
and hands it back to the app (SESSION_JS)."""
import base64
import hashlib
import hmac
import json
import re
import secrets
import time

from . import config

COOKIE = "rm_session"
SESSION_DAYS = 30
CODE_MINUTES = 10
MAX_TRIES = 5
RESEND_SECONDS = 30
EMAIL_RE = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")


def _secret() -> bytes:
    """APP_SESSION_SECRET if set, otherwise derived from secrets the app already has (never shown anywhere)."""
    own = config.get("APP_SESSION_SECRET")
    if own:
        return own.encode()
    base = "|".join(config.get(k) for k in ("APP_ACCESS_CODE", "SUPABASE_KEY", "ANTHROPIC_API_KEY", "SMTP_PASSWORD"))
    return hashlib.sha256(("retailmind-session|" + base).encode()).digest()


def valid_email(email: str) -> bool:
    return bool(EMAIL_RE.fullmatch((email or "").strip()))


# ---------------------------------------------------------------- one time code
def new_code() -> str:
    return f"{secrets.randbelow(1_000_000):06d}"


def code_hash(code: str, email: str) -> str:
    return hmac.new(_secret(), f"code|{email}|{code}".encode(), hashlib.sha256).hexdigest()


def start_challenge(name: str, email: str) -> tuple:
    """Returns (code, challenge). The challenge is kept in the session; the code goes out by email only."""
    code = new_code()
    email = email.strip().lower()
    return code, {"name": name.strip(), "email": email, "hash": code_hash(code, email),
                  "expires": time.time() + CODE_MINUTES * 60, "tries": 0, "sent": time.time()}


def check_code(challenge: dict, entered: str) -> str:
    """'' if correct, otherwise the reason."""
    if not challenge:
        return "Please request a code first."
    if time.time() > challenge["expires"]:
        return "This code has expired. Request a new one."
    if challenge["tries"] >= MAX_TRIES:
        return "Too many wrong attempts. Request a new code."
    challenge["tries"] += 1
    entered = re.sub(r"\D", "", entered or "")
    if not hmac.compare_digest(code_hash(entered, challenge["email"]), challenge["hash"]):
        left = MAX_TRIES - challenge["tries"]
        return f"That code is not right. {left} attempt{'s' if left != 1 else ''} left."
    return ""


def code_email(name: str, code: str) -> tuple:
    plain = (f"Hi {name or 'there'},\n\nyour sign-in code for RetailMind AI is: {code}\n\n"
             f"It is valid for {CODE_MINUTES} minutes. If you did not try to sign in, you can ignore this email.")
    html = f"""<p style="margin:0 0 14px">Hi {name or 'there'},</p>
<p style="margin:0 0 10px">your sign-in code for RetailMind AI is:</p>
<p style="margin:0 0 18px;font:700 32px/1 ui-monospace,Menlo,monospace;letter-spacing:.3em;color:#0C1A14">{code}</p>
<p style="margin:0;color:#5F6368;font-size:13px">Valid for {CODE_MINUTES} minutes. If you did not try to sign in,
you can ignore this email.</p>"""
    return plain, html


# ---------------------------------------------------------------- session cookie
def _b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).decode().rstrip("=")


def _unb64(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def make_token(name: str, email: str) -> str:
    body = _b64(json.dumps({"n": name, "e": email, "x": int(time.time()) + SESSION_DAYS * 86400},
                           separators=(",", ":")).encode())
    sig = _b64(hmac.new(_secret(), body.encode(), hashlib.sha256).digest())
    return f"{body}.{sig}"


def read_token(token: str) -> dict:
    """{'name', 'email'} for a valid, unexpired token, else {}."""
    try:
        body, sig = (token or "").split(".", 1)
        good = _b64(hmac.new(_secret(), body.encode(), hashlib.sha256).digest())
        if not hmac.compare_digest(sig, good):
            return {}
        data = json.loads(_unb64(body))
        if data.get("x", 0) < time.time() or not valid_email(data.get("e", "")):
            return {}
        return {"name": data.get("n", ""), "email": data["e"]}
    except Exception:
        return {}


# Browser side of the session: writes the token (data.write) or reads it and reports it back once.
SESSION_JS = """
export default function (component) {
  const { data, setStateValue } = component;
  const KEY = "%s";
  const days = %d;
  const write = data && typeof data.write === "string" ? data.write : null;
  const secure = location.protocol === "https:" ? "; Secure" : "";
  if (write !== null) {
    try {
      if (write) { localStorage.setItem(KEY, write); } else { localStorage.removeItem(KEY); }
    } catch (e) {}
    document.cookie = KEY + "=" + encodeURIComponent(write) + "; path=/; max-age=" +
      (write ? days * 86400 : 0) + "; SameSite=Lax" + secure;
    return;
  }
  let token = "";
  try { token = localStorage.getItem(KEY) || ""; } catch (e) {}
  if (!token) {
    const hit = document.cookie.split("; ").find((c) => c.startsWith(KEY + "="));
    if (hit) { token = decodeURIComponent(hit.slice(KEY.length + 1)); }
  }
  setStateValue("token", token);
}
""" % (COOKIE, SESSION_DAYS)
