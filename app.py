"""RetailMind AI: research on demand for marketing leaders. Student prototype (CBS)."""
import html
import json
import re
import time
from datetime import date, timedelta

import pandas as pd
import streamlit as st

from core import channels, config, engine, feedback, kb, llm, schedule, store

st.set_page_config(page_title="RetailMind AI", page_icon="assets/icon.png", layout="wide")

_DARK = (getattr(st.context.theme, "type", None) or "light").lower() == "dark"
_ACCENT = "#E0A526" if _DARK else "#1F6F4A"   # primary colour of the active theme
_ON_ACCENT = "#0C1A14" if _DARK else "#FFFFFF"
st.markdown(
    f"""<style>
    .block-container {{padding-top: 4.2rem; max-width: 1140px;}}
    /* Brand system shared with the landing page (core/landing.py). */
    h1, h2, h3, h4 {{text-transform: uppercase; letter-spacing: .02em;}}
    h1 {{line-height: 1 !important;}}
    .rm-chip {{display: inline-flex; align-items: center; gap: .5rem; font: 600 .74rem "RM Display", sans-serif;
              letter-spacing: .1em; text-transform: uppercase; margin-bottom: .55rem;}}
    .rm-chip span {{background: currentColor; padding: .16rem .55rem;}}
    .rm-chip span b {{color: var(--rm-chip-ink); font-weight: 600;}}
    .rm-chip i {{display: inline-block; width: 3px; height: 1.1rem; background: currentColor; box-shadow: 6px 0 0 currentColor; margin-right: 6px;}}
    h1.rm-title {{font: 700 clamp(2rem, 4.2vw, 2.9rem)/1 "RM Display", sans-serif !important; text-transform: uppercase;
        margin: 0 0 .9rem !important; padding: 0 !important;}}
    .rm-title [data-testid="stHeaderActionElements"] {{display: none;}}
    .rm-title .l2 {{display: flex; align-items: center; gap: .8rem; padding-left: 2.2rem;}}
    .rm-title .l2::before {{content: ""; width: 1.7rem; height: 3px; background: currentColor; opacity: .8;}}
    :root {{--rm-chip-ink: {"#0C1A14" if _DARK else "#F4F1EA"};}}
    /* Secondary text inherits the theme colour; 72% keeps it above 6:1 in both themes. */
    .rm-note {{opacity: .72; font-size: .88rem; line-height: 1.6;}}
    /* Signature: implications for practice are hypotheses, set apart from the evidence by a dashed frame. */
    .rm-hypothesis {{border: 1.5px dashed rgba(190, 135, 20, .85); background: rgba(214, 160, 40, .10);
                    padding: .65rem .9rem; margin: .4rem 0 .2rem;}}
    .rm-hypothesis b {{letter-spacing: .06em; text-transform: uppercase; font-size: .78rem;}}
    /* buttons: display font, cut corner on primary actions like the landing page */
    button[kind="primary"], button[kind="primaryFormSubmit"], button[kind="secondaryFormSubmit"], .stLinkButton a, .stDownloadButton button {{
        font-family: "RM Display", sans-serif; text-transform: uppercase; letter-spacing: .06em;}}
    button[kind="primary"] p, button[kind="primaryFormSubmit"] p, button[kind="secondaryFormSubmit"] p, .stLinkButton a p {{font-weight: 600;}}
    .rm-side {{font: 600 .9rem "RM Display", sans-serif; text-transform: uppercase; letter-spacing: .08em; margin: .2rem 0 .1rem;}}
    .rm-steps li {{margin-bottom: .55rem;}}
    button[kind="primary"], button[kind="primaryFormSubmit"] {{color: {_ON_ACCENT} !important;
        clip-path: polygon(0 0, calc(100% - 9px) 0, 100% 9px, 100% 100%, 0 100%);}}
    button[kind="primary"] p, button[kind="primaryFormSubmit"] p {{color: {_ON_ACCENT} !important;}}
    /* labels, tabs, sidebar navigation in small caps mono */
    [data-testid="stWidgetLabel"] p, [data-testid="stMetricLabel"] p {{text-transform: uppercase; letter-spacing: .06em; font-size: .74rem; opacity: .8;}}
    /* tabs as separate, clearly bordered options instead of words in one line */
    .stTabs [role="tablist"] {{gap: .9rem; flex-wrap: wrap; padding-bottom: .5rem; border-bottom: none !important;}}
    .stTabs [data-testid="stTab"] {{border: 1px solid rgba(128, 128, 128, .38); padding: .65rem 1.2rem; height: auto;
        background: transparent; transition: border-color .15s, background .15s;}}
    .stTabs [data-testid="stTab"] p {{text-transform: uppercase; letter-spacing: .06em; font-size: .78rem;}}
    .stTabs [data-testid="stTab"]:hover {{border-color: {_ACCENT};}}
    .stTabs [data-testid="stTab"][aria-selected="true"] {{border-color: {_ACCENT};
        background: {"rgba(224,165,38,.12)" if _DARK else "rgba(31,111,74,.10)"}; box-shadow: inset 0 -3px 0 {_ACCENT};}}
    .stTabs [role="tabpanel"] {{padding-top: .9rem;}}
    [data-testid="stSidebarNavLink"] span, [data-testid="stSidebar"] [data-testid="stPageLink"] p {{text-transform: uppercase; letter-spacing: .05em; font-size: .78rem;}}
    [data-testid="stSidebar"] [data-testid="stPageLink"] {{margin: 0;}}
    [data-testid="stSidebar"] [data-testid="stExpander"] summary p {{text-transform: uppercase; letter-spacing: .06em; font-size: .74rem;}}
    [data-testid="stNavSectionHeader"] {{font-family: "RM Display", sans-serif; text-transform: uppercase; letter-spacing: .1em; font-size: .72rem;}}
    [data-testid="stMetricValue"] {{font-family: "RM Display", sans-serif;}}
    [data-testid="stExpander"] summary p {{font-weight: 500;}}
    .stApp::before {{content: ""; position: fixed; inset: 0; pointer-events: none; z-index: 0; opacity: {".06" if _DARK else ".035"};
        background-image: url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='160' height='160'><filter id='n'><feTurbulence type='fractalNoise' baseFrequency='.9' numOctaves='2'/></filter><rect width='100%' height='100%' filter='url(%23n)'/></svg>");}}
    </style>""",
    unsafe_allow_html=True,
)

DISCLAIMER = "Student prototype, CBS International Business School."
PRESETS = [
    ("Weekly research report on Telegram", {"format": "report", "channel": "telegram", "freq_type": "weekly", "weekday": 4, "hour": 8}),
    ("LinkedIn post draft every Monday", {"format": "linkedin", "channel": "email", "freq_type": "weekly", "weekday": 0, "hour": 8}),
    ("Key insights by email every 3 days", {"format": "insights", "channel": "email", "freq_type": "every_n_days", "interval_days": 3, "hour": 7}),
    ("Meeting one-pager every Monday by email", {"format": "onepager", "channel": "email", "freq_type": "weekly", "weekday": 0, "hour": 7}),
    ("Weekly report in a Teams channel", {"format": "report", "channel": "teams", "freq_type": "weekly", "weekday": 4, "hour": 9}),
]


# ------------------------------------------------------------------ access and profile
def public_briefing(bid: str):
    """Read only page for one briefing (link from Teams, Telegram or mail). The id is a random UUID."""
    import markdown as mdlib

    from core import landing

    st.markdown(landing.CSS + landing.BRIEF_CSS, unsafe_allow_html=True)
    try:
        d = store.get_delivery(bid)
    except Exception:
        d = {}
    app_url = channels.briefing_url()
    if not d or d.get("status") != "sent" or not d.get("content"):
        st.markdown(landing.briefing_page({}, "<h2>Briefing not found</h2><p>This link is not valid any more, or the "
                    "briefing is still being written. Open RetailMind AI to see your briefings.</p>",
                    "RetailMind AI", "", {"Open RetailMind AI": app_url}), unsafe_allow_html=True)
        return
    body = mdlib.markdown(html.escape(d["content"], quote=False))
    title = f"{llm.FORMATS.get(d.get('format'), 'Briefing')} · {', '.join(d.get('topics') or []) or 'All topics'}"
    first = next((ln.lstrip("# ").strip() for ln in d["content"].splitlines() if ln.strip()), "")
    link = channels.briefing_url(d["id"])
    links = {"Open RetailMind AI": app_url, "Share in Teams": channels.teams_share_url(link, first),
             "Forward to my team": channels.forward_mail_url("Worth a look: " + title, first, link)}
    st.markdown(landing.briefing_page(d, body, html.escape(title), schedule.local_str(d.get("created_at")), links),
                unsafe_allow_html=True)


def login_required() -> bool:
    """In production (APP_ACCESS_CODE set) everyone signs in; locally the sidebar profile form is enough."""
    return bool(config.get("APP_ACCESS_CODE"))


def load_channels(p: dict):
    try:
        p["telegram"] = store.telegram_chat_id(p["email"])
    except Exception:
        p["telegram"] = ""
    for key, field in (("teams", "teams_webhook"),):
        try:
            p[key] = store.channel_value(p["email"], field)
        except Exception:
            p[key] = ""


def sign_in(name: str, email: str, remember: bool = True):
    from core import auth

    p = st.session_state.setdefault("profile", {"name": "", "email": "", "telegram": "", "teams": ""})
    p.update(name=name.strip(), email=email.strip().lower())
    load_channels(p)
    st.session_state.authed = True
    st.session_state.pop("login", None)
    st.session_state.pop("signed_out", None)
    if remember:
        st.session_state.pending_cookie = auth.make_token(p["name"], p["email"])


def sign_out():
    st.session_state.authed = False
    st.session_state.signed_out = True
    st.session_state.pending_cookie = ""
    st.session_state.profile = {"name": "", "email": "", "telegram": "", "teams": ""}
    for key in ("messages", "proposal", "login"):
        st.session_state.pop(key, None)


_SESSION_COMPONENT = None


def session_bridge(**kwargs):
    """Mounts the browser component that stores the sign-in token or reads it back (see auth.SESSION_JS)."""
    global _SESSION_COMPONENT
    from core import auth

    if _SESSION_COMPONENT is None:
        _SESSION_COMPONENT = st.components.v2.component("rm_session_bridge", js=auth.SESSION_JS)
    return _SESSION_COMPONENT(height=0, **kwargs)


def restore_session():
    """Signs the person in again from the stored token, e.g. after the reload that switches light and dark mode.
    Returns False while the browser has not reported its token yet."""
    from urllib.parse import unquote

    from core import auth

    if st.session_state.get("authed") or st.session_state.get("signed_out"):
        return True
    # Fast path where the server sees cookies (local runs, most hosts).
    try:
        token = st.context.cookies.get(auth.COOKIE)
    except Exception:
        token = None
    data = auth.read_token(unquote(token)) if token else {}
    if not data:
        # Streamlit Community Cloud strips app cookies, so ask the browser itself.
        result = session_bridge(key="rm_session_read", on_token_change=lambda: None)
        token = getattr(result, "token", None)
        if token is None:
            return False
        data = auth.read_token(token) if token else {}
    if data:
        sign_in(data["name"], data["email"], remember=False)
    return True


def write_cookie():
    """Stores (or clears) the sign-in token in this browser."""
    if "pending_cookie" in st.session_state:
        session_bridge(key="rm_session_write", data={"write": st.session_state.pop("pending_cookie")})


@st.dialog("Sign in to RetailMind AI", icon=":material/login:")
def login_dialog():
    from core import auth

    team_code = config.get("APP_ACCESS_CODE")
    ch = st.session_state.get("login")
    if not ch:
        st.markdown("Enter your name and work email. We send you a six digit code to confirm it is you. "
                    "After that this device remembers you for 30 days.")
        with st.form("login_form", border=False):
            name = st.text_input("Name", placeholder="Kim Weber")
            email = st.text_input("Email", placeholder="kim.weber@company.com")
            with st.expander("Have a team code instead?"):
                code = st.text_input("Team code", type="password", help="Shown in the pitch deck. Skips the email step.")
            send = st.form_submit_button("Send code", type="primary", width="stretch")
        if not send:
            return
        if not name.strip() or not auth.valid_email(email):
            st.error("Please enter your name and a valid email address.")
            return
        if code.strip():
            if team_code and code.strip() == team_code:
                sign_in(name, email)
                st.rerun()
            st.error("This team code is not right.")
            return
        last = st.session_state.get("login_last_sent", 0)
        if time.time() - last < auth.RESEND_SECONDS:
            st.warning("A code was just sent. Please wait a few seconds before requesting another one.")
            return
        number, challenge = auth.start_challenge(name, email)
        plain, inner = auth.code_email(name.strip(), number)
        try:
            channels.send_email(challenge["email"], f"Your RetailMind AI sign-in code: {number}", plain,
                                channels._wrap("Your sign-in code", inner, config.get("APP_URL")))
        except Exception as exc:
            st.error(f"The code could not be sent: {exc}. Use the team code instead.")
            return
        st.session_state.login = challenge
        st.session_state.login_last_sent = time.time()
        st.rerun(scope="fragment")
    st.markdown(f"We sent a six digit code to **{html.escape(ch['email'])}**. It is valid for 10 minutes.  \n"
                f"Nothing there? Look in your **spam folder**; the sender is retailmind.cbs@gmail.com.")
    with st.form("code_form", border=False):
        entered = st.text_input("Code", max_chars=7, placeholder="123456")
        ok = st.form_submit_button("Sign in", type="primary", width="stretch")
    if ok:
        problem = auth.check_code(ch, entered)
        if not problem:
            sign_in(ch["name"], ch["email"])
            st.rerun()
        st.error(problem)
    if st.button("Use another email or send a new code", type="tertiary"):
        st.session_state.pop("login", None)
        st.rerun(scope="fragment")


def gate():
    bid = st.query_params.get("b")
    if bid:
        public_briefing(bid)
        st.stop()
    if not login_required():
        return
    if not restore_session():
        # One short moment until the browser has said whether it holds a sign-in.
        st.markdown("<div style='height:40vh'></div>", unsafe_allow_html=True)
        st.stop()
    write_cookie()
    if st.session_state.get("authed"):
        return
    from core import landing

    st.markdown(landing.CSS, unsafe_allow_html=True)
    # After signing out the browser keeps the (now empty) sidebar panel open; the landing page has none.
    st.markdown("<style>[data-testid='stSidebar'], [data-testid='stSidebarCollapsedControl'], "
                "[data-testid='stExpandSidebarButton'], [data-testid='stSidebarCollapseButton'] {display: none !important;}</style>",
                unsafe_allow_html=True)
    with st.container(key="rm_top"):
        c1, c2, c3 = st.columns([2.2, 3.6, 1.4], vertical_alignment="center")
        c1.markdown(landing.brand(), unsafe_allow_html=True)
        c2.markdown(landing.NAV, unsafe_allow_html=True)
        if c3.button("Sign in", key="signin_top", width="stretch", type="primary"):
            login_dialog()
    n, topics = len(kb.articles()), len(kb.topics())
    st.markdown(landing.hero(n, topics), unsafe_allow_html=True)
    st.markdown(landing.sections(n), unsafe_allow_html=True)
    st.stop()


def profile_sidebar():
    dark = (getattr(st.context.theme, "type", None) or "light").lower() == "dark"
    st.logo(f"assets/logo_on_{'dark' if dark else 'light'}.png", size="large", icon_image="assets/icon.png")
    p = st.session_state.setdefault("profile", {"name": "", "email": "", "telegram": "", "teams": ""})
    p.setdefault("teams", "")
    with st.sidebar:
        st.markdown('<div class="rm-side">Profile</div>', unsafe_allow_html=True)
        if login_required():
            st.markdown(f"**{html.escape(p['name'] or 'Signed in')}**  \n{html.escape(p['email'])}")
            if st.button("Sign out", icon=":material/logout:", width="stretch"):
                sign_out()
                st.rerun()
        else:
            with st.form("profile_form"):
                name = st.text_input("Name", p["name"])
                email = st.text_input("Email", p["email"], help="Your automations are stored under this address.")
                if st.form_submit_button("Save profile"):
                    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email.strip()):
                        st.error("Please enter a valid email address.")
                    else:
                        p.update(name=name.strip(), email=email.strip().lower())
                        load_channels(p)
                        st.rerun()
        if p["email"]:
            if not login_required():
                st.caption(f"Signed in as {p['email']}")
            telegram_box(p)
            teams_box(p)
            if "flash_channel" in st.session_state:
                st.success(st.session_state.pop("flash_channel"))
        st.divider()
        appearance_toggle()
        st.caption(f"**RetailMind AI**  \n{DISCLAIMER}")


PAGE_PATHS = ["", "automations", "research", "analytics", "knowledge-base", "delivery-log", "workflow", "system-check",
              "ask", "claim-check"]

# Streamlit keeps each visitor's theme choice ("Light", "Dark" or "System") in that browser's
# localStorage and reads it when the page loads. Writing it there and reloading switches the theme
# for this visitor only. The key carries an internal version number, so a few versions are written.
THEME_SCRIPT = """<script>
(function () {
  const choice = %s;
  const pages = %s;
  const path = window.location.pathname.replace(/\\/+$/, "");
  let base = path;
  for (const p of pages) {
    if (p && path.endsWith("/" + p)) { base = path.slice(0, -(p.length + 1)); break; }
  }
  for (const p of pages) {
    const full = (base + "/" + p).replace(/\\/+$/, "") || "/";
    for (const variant of new Set([full, full + "/"])) {
      for (let v = 2; v <= 5; v++) {
        window.localStorage.setItem("stActiveTheme-" + variant + "-v" + v, JSON.stringify(choice));
      }
    }
  }
  window.location.reload();
})();
</script>"""


def appearance_toggle():
    """Light/dark switch for demos. Without it the app follows the system setting."""
    current = (getattr(st.context.theme, "type", None) or "light").lower()
    dark = st.toggle(
        ":material/dark_mode: Dark mode",
        value=current == "dark",
        help="Switches between light and dark for this browser. The page reloads: you stay signed in, the current chat starts fresh.",
    )
    if dark != (current == "dark"):
        st.html(THEME_SCRIPT % (json.dumps("Dark" if dark else "Light"), json.dumps(PAGE_PATHS)),
                unsafe_allow_javascript=True)


@st.cache_data(show_spinner=False)
def qr_png(text: str) -> bytes:
    import io

    import qrcode

    buf = io.BytesIO()
    qrcode.make(text, border=2).save(buf, format="PNG")
    return buf.getvalue()


TELEGRAM_STEPS = """**Before you start:** install the **Telegram app** on your phone or computer and log in.
Telegram in the browser (web.telegram.org) does not pass on the code from the link, so use the app.

1. **Open the bot.** Scan the QR code with your phone camera or click *Open RetailMind in Telegram*.
   The chat with @{bot} opens in the app.
2. **Press START** at the bottom of the chat. If you only see a message field, type `/start` and send it.
3. **Send your personal code** as a normal message in the same chat: copy it from the grey box, paste, send.
   The bot does not reply yet. That is normal.
4. **Click Check connection** here. You get a welcome message in Telegram and the sidebar shows *Connected*.

**Not working?** Send the code once more and check again. Do it within 24 hours: Telegram keeps messages
to the bot for one day only. Each email address has its own code."""


def telegram_box(p: dict):
    st.markdown('<div class="rm-side">Telegram</div>', unsafe_allow_html=True)
    if p.get("telegram"):
        st.markdown(":green-badge[:material/check: Connected]")
        if st.session_state.pop("flash_tg", False):
            st.success("Connected. A welcome message is waiting in Telegram.")
        return
    if not config.has("TELEGRAM_BOT_TOKEN"):
        st.caption("Telegram is not set up yet (see System check).")
        return
    st.caption("Not connected yet. Takes about 2 minutes, you need the Telegram app.")
    if st.button("Connect Telegram", icon=":material/send:", width="stretch", type="primary"):
        telegram_dialog(p)


@st.dialog("Connect Telegram", width="large", icon=":material/send:")
def telegram_dialog(p: dict):
    try:
        link = channels.connect_link(p["email"])
        bot = channels.bot_username()
    except Exception as exc:
        st.error(f"Telegram bot not reachable: {exc}")
        return
    left, right = st.columns([1.35, 1], gap="large")
    with left:
        st.markdown(TELEGRAM_STEPS.format(bot=bot))
    with right:
        st.image(qr_png(link), width=190, caption="Step 1: scan with your phone camera")
        st.link_button("Open RetailMind in Telegram", link, width="stretch")
        st.caption("Step 3: your personal code. Use the copy icon on the right.")
        st.code(channels.connect_code(p["email"]), language=None)
        check = st.button("Check connection", width="stretch", type="primary")
    if not check:
        return
    try:
        chat_id = channels.find_chat_id(p["email"])
    except Exception as exc:
        st.error(str(exc))
        return
    if not chat_id:
        try:
            plain = channels.start_without_code_seen()
        except Exception:
            plain = False
        if plain:
            st.warning("The bot received a Start, but not your code yet. Send the code from the grey box "
                       "as a message in the bot chat (step 3), then check again.")
        else:
            st.warning("Nothing from you has reached the bot yet. Open the bot in the Telegram app, press "
                       "Start and send your code (steps 1 to 3), then check again.")
        return
    p["telegram"] = chat_id
    try:
        store.set_telegram_chat_id(p["email"], chat_id)
        channels.send_telegram(chat_id, f"*RetailMind AI*\nHi {p['name'] or 'there'}, your Telegram is connected. Briefings you set up for Telegram will arrive here.")
    except Exception:
        pass
    st.session_state.flash_tg = True
    st.rerun()


TEAMS_STEPS = """**Each person connects their own channel.** The workflow belongs to you, not to the channel,
so you can pick any channel or group chat you are a member of (private channels are not supported).

1. **In Microsoft Teams, open the channel** that should receive the briefings. Click the three dots next to the
   channel name and choose **Workflows**.
2. **Search for "webhook"** and pick **Send webhook alerts to a channel** (for a group chat: *Send webhook alerts to a chat*).
3. **Name it "RetailMind"**, check team and channel, then click **Next** and **Add workflow** (Speichern).
4. **Copy the address** Teams shows at the end (it starts with https://). If you closed the window: Workflows,
   open your workflow, the address is in the first step *When a Teams webhook request is received*.
5. **Paste it here and click Connect and send test.** A short card appears in the channel."""

def teams_box(p: dict):
    st.markdown('<div class="rm-side">Microsoft Teams</div>', unsafe_allow_html=True)
    if p.get("teams"):
        c1, c2 = st.columns([1.3, 1], vertical_alignment="center")
        c1.markdown(":green-badge[:material/check: Connected]")
        if c2.button("Change", key="teams_change", width="stretch"):
            teams_dialog(p)
        return
    st.caption("Post briefings into a Teams channel of your choice.")
    if st.button("Connect Teams", icon=":material/groups:", width="stretch"):
        teams_dialog(p)


@st.dialog("Connect Microsoft Teams", width="large", icon=":material/groups:")
def teams_dialog(p: dict):
    st.markdown(TEAMS_STEPS)
    url = st.text_input("Workflow address from Teams", type="password", placeholder="https://...",
                        help="Treat it like a password: anyone with this address can post into your channel.")
    if st.button("Connect and send test", type="primary", width="stretch"):
        try:
            channels.check_teams_url(url)
            channels.send_teams(url, channels.teams_test_card())
        except Exception as exc:
            st.error(str(exc))
            return
        p["teams"] = url.strip()
        try:
            store.set_channel_value(p["email"], "teams_webhook", p["teams"])
        except Exception as exc:
            st.warning(str(exc))
        st.session_state.flash_channel = "Teams connected. A test card is waiting in your channel."
        st.rerun()


def share_row(title: str, text: str, link: str, key: str, piece: dict = None, fmt: str = ""):
    """Share and export buttons under a briefing."""
    cols = st.columns(3)
    cols[0].link_button("Share in Teams", channels.teams_share_url(link, text), icon=":material/groups:", width="stretch")
    cols[1].link_button("Forward to my team", channels.forward_mail_url("Worth a look: " + title, text, link),
                        icon=":material/forward_to_inbox:", width="stretch")
    if piece and piece.get("brief") and fmt != "linkedin":
        from core import onepager

        try:
            pdf = onepager.build_pdf(piece["brief"], piece["title"], piece.get("topics") or [], piece["sources"])
            cols[2].download_button("Meeting one-pager (PDF)", pdf, file_name="RetailMind_one-pager.pdf",
                                    mime="application/pdf", icon=":material/picture_as_pdf:", width="stretch", key=f"pdf_{key}")
        except Exception as exc:
            cols[2].caption(f"PDF not available: {exc}")
    else:
        cols[2].link_button("Open in browser", link, icon=":material/open_in_new:", width="stretch")


def need_profile() -> dict:
    p = st.session_state.profile
    if not p["email"]:
        st.info("Sign in first (top right on the start page). Your deliveries go to that email address.")
        st.stop()
    return p


PAGE_GROUP = {"Automations": "Briefings", "Ask the research": "Research", "Analytics": "Behind the scenes",
              "Knowledge base": "Behind the scenes", "Delivery log": "Behind the scenes", "Workflow": "Behind the scenes",
              "System check": "Behind the scenes"}


def header(title: str, lead: str):
    """Page title in the landing page style: chip, two line uppercase title with a dash, short lead."""
    words = title.split()
    first, last = (" ".join(words[:-1]), words[-1]) if len(words) > 1 else (title, "")
    group = PAGE_GROUP.get(title, "RetailMind AI")
    line2 = f'<span class="l2">{html.escape(last)}</span>' if last else ""
    st.markdown(f'<div class="rm-chip"><span><b>{html.escape(group)}</b></span><i></i></div>'
                f'<h1 class="rm-title">{html.escape(first)}{line2}</h1>'
                f'<p class="rm-note">{lead}</p>', unsafe_allow_html=True)


def source_list(ids):
    lookup = {a["id"]: a for a in kb.articles()}
    for i in ids:
        a = lookup[i]
        flag = "" if a["checked"] else "  ·  not yet verified"
        st.markdown(f"{kb.reference(a, 'md')}{flag}")


# ------------------------------------------------------------------ answers
HYPOTHESIS = re.compile(r"^\**\s*For (?:REWE|your business|marketing practice) \(hypothesis\):?\s*\**\s*", re.I)


def render_answer(text: str, ids: list):
    """Evidence as normal text with APA citations; the practice implication in a dashed hypothesis frame."""
    body, hypotheses = [], []
    for line in text.splitlines():
        (hypotheses if HYPOTHESIS.match(line.strip()) else body).append(line)
    st.markdown("\n".join(body).strip())
    for h in hypotheses:
        claim = html.escape(HYPOTHESIS.sub("", h.strip()))
        st.markdown(f'<div class="rm-hypothesis"><b>For marketing practice · hypothesis</b><br>{claim}</div>', unsafe_allow_html=True)
    if ids:
        with st.expander(f":material/menu_book: Evidence · {len(ids)} peer reviewed source{'s' if len(ids) > 1 else ''} (APA 7)"):
            source_list(ids)
    st.caption(":material/auto_awesome: Written by AI from the sources above. Check them before you act on it.")


# ------------------------------------------------------------------ pipeline panel
def pipeline_panel(trace: dict, label: str = "How this answer was built"):
    """Shows the real steps of one run: topic → sources → Claude → evidence check → channel."""
    if not trace:
        return
    lookup = kb.by_id()
    with st.expander(f":material/account_tree: {label}"):
        steps = st.columns(5)
        topics = ", ".join(trace.get("topics") or []) or "All topics"
        with steps[0]:
            st.markdown("**1 · Topic**")
            st.caption(f"{topics}  \n{trace.get('pool', '?')} peer reviewed articles in scope")
        with steps[1]:
            st.markdown("**2 · Sources**")
            ids = trace.get("sources") or []
            if ids:
                st.caption("  \n".join(
                    f"[{kb.intext(lookup[i])}]({kb.doi_url(lookup[i])})" if i in lookup and lookup[i]["doi"] else i for i in ids))
            else:
                st.caption("No source cited")
        with steps[2]:
            st.markdown("**3 · Claude**")
            tokens_in, tokens_out = trace.get("input_tokens") or 0, trace.get("output_tokens") or 0
            lines = [str(trace.get("model") or llm.model_name())]
            if trace.get("latency_ms"):
                lines.append(f"{trace['latency_ms'] / 1000:.1f} s")
            if tokens_in or tokens_out:
                lines.append(f"{tokens_in:,} in · {tokens_out:,} out tokens")
                lines.append(f"≈ {config.cost_usd(tokens_in, tokens_out) * 100:.2f} US cents")
            st.caption("  \n".join(lines))
        with steps[3]:
            st.markdown("**4 · Evidence check**")
            kept, removed = trace.get("citations_kept", len(ids)), trace.get("citations_removed", 0)
            check = [f"{kept} citation{'s' if kept != 1 else ''} verified against the dataset"]
            check.append(f"{removed} unsupported citation{'s' if removed != 1 else ''} removed" if removed else "no unsupported citation")
            if trace.get("auto_score"):
                check.append(f"groundedness check: {trace['auto_score']} / 5")
            st.caption("  \n".join(check))
        with steps[4]:
            st.markdown("**5 · Channel**")
            channel = trace.get("channel") or "In the app"
            detail = trace.get("delivery") or ""
            st.caption(f"{channel}" + (f"  \n{detail}" if detail else ""))
        st.caption("Costs use the list price of Claude Sonnet 5.5 (2 USD per million input and 10 USD per million output tokens).")


def trace_from_record(r: dict) -> dict:
    """Rebuilds a pipeline view for stored briefings (older runs have fewer details)."""
    return {
        "topics": r.get("topics") or [], "pool": len(kb.by_topics(r.get("topics") or [])),
        "sources": r.get("cited_ids") or [], "model": r.get("model"), "latency_ms": r.get("latency_ms"),
        "citations_kept": r.get("n_citations") if r.get("n_citations") is not None else len(r.get("cited_ids") or []),
        "auto_score": r.get("auto_score"), "channel": llm.CHANNELS.get(r.get("channel"), r.get("channel")),
    }


# ------------------------------------------------------------------ page: chat
RESEARCH_MODES = {"ask": ":material/forum: Ask a question", "claim": ":material/fact_check: Check a claim"}
RESEARCH_LEADS = {
    "ask": "Answers come only from the curated set of peer reviewed articles. Every claim carries its source.",
    "claim": "Test a marketing assumption against the peer reviewed dataset. RetailMind shows the evidence and the "
             "counter-evidence, or says plainly that the dataset has none.",
}


def page_research():
    """Ask the research and Claim check on one page, switched at the top."""
    mode = st.session_state.get("research_mode") or "ask"
    header("Ask the research", RESEARCH_LEADS[mode])
    mode = st.segmented_control("What do you want to do?", list(RESEARCH_MODES), format_func=RESEARCH_MODES.get,
                                key="research_mode", default="ask") or "ask"
    if mode == "claim":
        claim_body()
    else:
        chat_body()


def chat_body():
    selected = st.multiselect("Limit to topics (optional)", kb.topics(), placeholder="All topics")
    chat = st.session_state.setdefault("chat", [])
    if not chat:
        st.markdown("**Try one of these**")
        cols = st.columns(3)
        examples = [
            "Does offering fewer product variants really increase sales?",
            "What makes loyalty card campaigns more effective?",
            "How far should we personalise app offers?",
        ]
        for col, ex in zip(cols, examples):
            if col.button(ex, width="stretch"):
                st.session_state.pending_question = ex
                st.rerun()
    for n, m in enumerate(chat):
        with st.chat_message(m["role"]):
            if m["role"] == "assistant":
                render_answer(m["content"], m.get("sources") or [])
                pipeline_panel(m.get("trace"))
            else:
                st.markdown(m["content"])
            if m["role"] == "assistant" and m.get("interaction_id"):
                rating_widget(m, f"chat_{n}")
    question = st.chat_input("Ask a question about consumer psychology in retail") or st.session_state.pop("pending_question", None)
    if question:
        with st.chat_message("user"):
            st.markdown(question)
        pool = kb.by_topics(selected)
        with st.chat_message("assistant"):
            try:
                with st.spinner(f"Reading {len(pool)} peer reviewed articles"):
                    guidance = feedback.guidance_prompt(feedback.learned_guidance())
                    started = time.time()
                    trace = {"topics": selected or ["All topics"], "channel": "In the app (chat)"}
                    answer, ids = llm.answer_with_citations(question, pool, chat, guidance, trace)
                    latency = int((time.time() - started) * 1000)
            except Exception as exc:
                st.error(f"The language model could not be reached: {exc}")
                return
            render_answer(answer, ids)
        interaction_id = None
        try:
            interaction_id = store.log_interaction({
                "email": st.session_state.profile.get("email"), "kind": "chat", "question": question, "answer": answer,
                "cited_ids": ids, "topics": selected or feedback.topics_of(ids), "model": llm.model_name(),
                "latency_ms": latency, **feedback.metrics(answer, ids),
            })
        except Exception:
            pass  # analytics must never block an answer
        chat.append({"role": "user", "content": question})
        chat.append({"role": "assistant", "content": answer, "sources": ids, "interaction_id": interaction_id, "trace": trace})
        st.rerun()
    if chat and st.button("Clear conversation"):
        st.session_state.chat = []
        st.rerun()


# ------------------------------------------------------------------ page: automations
def describe_sub(s: dict) -> str:
    topics = ", ".join(kb.topic_name(t) for t in (s.get("topics") or [])) or "All topics"
    return f"**{llm.FORMATS[s['format']]}** via **{llm.CHANNELS.get(engine.effective_channel(s), s['channel'])}**  ·  {schedule.describe(s)}  ·  {topics}"


def save_sub(p: dict, spec: dict):
    if spec["channel"] == "teams" and not p.get("teams"):
        st.error("Connect Teams first: click **Connect Teams** in the sidebar and follow the steps.")
        return
    if spec["channel"] == "telegram" and not p.get("telegram"):
        st.error("Connect Telegram first: click **Connect Telegram** in the sidebar and follow the four steps.")
        return
    # the column is still called "whatsapp" in the database; it holds the Telegram chat id
    sub = {"user_name": p["name"], "email": p["email"], "whatsapp": p.get("telegram", ""),
           "teams_webhook": p.get("teams", ""), **spec}
    sub["topics"] = spec.get("topics") or []
    try:
        store.add_subscription(sub)
    except Exception as exc:
        st.error(f"Could not save: {exc}")
        return
    st.session_state.pop("proposal", None)
    st.session_state.flash = "Automation saved."
    st.rerun()


def automation_data(email: str):
    subs = store.list_subscriptions(email)
    last = {}
    for d in store.list_deliveries(email, 60):  # newest first
        last.setdefault(d.get("subscription_id"), d)
    return subs, last


def is_hot(subs: list, last: dict) -> bool:
    """True while a run is due or running: then the list refreshes every 3 seconds instead of every 30."""
    now = schedule.now_utc()

    def when(ts):
        try:
            return schedule.parse(ts)
        except Exception:
            return None

    due = any(s.get("active") and when(s.get("next_run_at")) and when(s["next_run_at"]) <= now for s in subs)
    running = any(d.get("status") == "running" and when(d.get("created_at"))
                  and now - when(d["created_at"]) < timedelta(minutes=10) for d in last.values())
    return due or running


def flow_view(slot, s: dict, last: dict = None, live_step: str = None, since: int = 0):
    from core import workflow

    state = workflow.automation_state(s, last, live_step, since)
    dark = (getattr(st.context.theme, "type", None) or "light").lower() == "dark"
    slot.iframe(workflow.build_live_html(s, state, dark), height=228)


SORTS = {
    "Next delivery": "next",
    "Newest first": "newest",
    "Oldest first": "oldest",
    "Topic (A to Z)": "topic",
    "Channel": "channel",
    "Format": "format",
}


def sort_subs(subs: list, label: str) -> list:
    """Sorts the automations for the list. Paused ones go to the end when sorting by next delivery."""
    mode = SORTS.get(label, "next")
    created = lambda s: s.get("created_at") or ""
    topic = lambda s: (", ".join(sorted(s.get("topics") or [])) or "~ all topics").lower()
    if mode == "newest":
        return sorted(subs, key=created, reverse=True)
    if mode == "oldest":
        return sorted(subs, key=created)
    if mode == "topic":
        return sorted(subs, key=lambda s: (topic(s), s.get("next_run_at") or ""))
    if mode == "channel":
        return sorted(subs, key=lambda s: (llm.CHANNELS.get(s.get("channel"), s.get("channel") or ""), s.get("next_run_at") or ""))
    if mode == "format":
        return sorted(subs, key=lambda s: (llm.FORMATS.get(s.get("format"), s.get("format") or ""), s.get("next_run_at") or ""))
    return sorted(subs, key=lambda s: (not s.get("active"), s.get("next_run_at") or "9999"))


def automation_list(p: dict, was_hot: bool):
    try:
        subs, last = automation_data(p["email"])
    except Exception as exc:
        st.error(f"Storage is not reachable: {exc}")
        return
    if is_hot(subs, last) != was_hot:
        st.rerun()  # switch between fast and slow refresh
    left, right = st.columns([3, 1.3], vertical_alignment="bottom")
    left.caption(f"{len(subs)} automation{'s' if len(subs) != 1 else ''}")
    order = right.selectbox("Sort by", list(SORTS), key="auto_sort")
    for s in sort_subs(subs, order):
        with st.container(border=True):
            st.markdown(describe_sub(s))
            state = ":green-badge[:material/schedule: Active]" if s.get("active") else ":orange-badge[:material/pause: Paused]"
            nxt = schedule.local_str(s["next_run_at"]) if s.get("active") else "paused"
            st.markdown(f"{state} <span class='rm-note'>Next: {nxt}  ·  Last sent: {schedule.local_str(s.get('last_run_at'))}</span>",
                        unsafe_allow_html=True)
            slot = st.empty()
            flow_view(slot, s, last.get(s["id"]))
            c1, c2, c3, _ = st.columns([1, 1, 1, 3])
            if c1.button("Send now", key=f"now_{s['id']}", type="primary", width="stretch"):
                since = int(schedule.now_utc().timestamp() * 1000)
                result = engine.run(s, trigger="manual", progress=lambda step: flow_view(slot, s, None, step, since))
                st.session_state[f"result_{s['id']}"] = result
                st.rerun()
            if c2.button("Resume" if not s.get("active") else "Pause", key=f"tog_{s['id']}", width="stretch"):
                changes = {"active": not s.get("active")}
                if changes["active"]:
                    changes["next_run_at"] = schedule.iso(schedule.next_run({**s, "next_run_at": None}))
                store.update_subscription(s["id"], changes)
                st.rerun()
            if c3.button("Delete", key=f"del_{s['id']}", width="stretch"):
                store.delete_subscription(s["id"])
                st.rerun()
            result = st.session_state.get(f"result_{s['id']}")
            if result:
                if result["status"] == "sent":
                    st.success(result["detail"])
                else:
                    st.error(f"Not delivered: {result['detail']}")
                if result.get("piece"):
                    with st.expander("What was written", expanded=result["status"] != "sent"):
                        show_piece(s, result["piece"])


def migrate_topics_once():
    if not st.session_state.get("topics_migrated"):
        st.session_state.topics_migrated = True
        try:
            kb.migrate_topics()
        except Exception:
            pass


def page_automations():
    migrate_topics_once()
    p = need_profile()
    header("Automations", "Choose what you want to receive, where and how often. Times are Central European Time.")
    if "flash" in st.session_state:
        st.success(st.session_state.pop("flash"))
    all_topics = kb.topics()

    tab_say, tab_quick, tab_form = st.tabs(["Say it in your own words", "Quick start", "Set it up step by step"])

    with tab_say:
        with st.form("nl_form"):
            text = st.text_input(
                "What would you like to receive?",
                placeholder="Send me a Telegram report on loyalty programmes every Friday at 8",
            )
            go = st.form_submit_button("Interpret", type="primary")
        if go and text.strip():
            try:
                with st.spinner("Interpreting your request"):
                    st.session_state.proposal = llm.parse_automation(text.strip(), all_topics)
            except Exception as exc:
                st.error(str(exc))
        if st.session_state.get("proposal"):
            prop = st.session_state.proposal
            st.markdown("**This is what I understood**")
            st.markdown(describe_sub(prop))
            c1, c2, _ = st.columns([1, 1, 4])
            if c1.button("Save automation", type="primary"):
                save_sub(p, prop)
            if c2.button("Discard"):
                st.session_state.pop("proposal")
                st.rerun()

    with tab_quick:
        topics_q = st.multiselect("Topics", all_topics, placeholder="All topics", key="quick_topics")
        for label, spec in PRESETS:
            c1, c2 = st.columns([4, 1])
            c1.markdown(f"**{label}**  \n<span class='rm-note'>{schedule.describe(spec)}</span>", unsafe_allow_html=True)
            if c2.button("Add", key=f"preset_{label}", width="stretch"):
                save_sub(p, {**spec, "topics": topics_q})

    with tab_form:
        with st.form("manual_form"):
            topics_m = st.multiselect("Topic", all_topics, placeholder="All topics")
            c1, c2 = st.columns(2)
            fmt = c1.selectbox("Format", list(llm.FORMATS), format_func=llm.FORMATS.get)
            channel = c2.selectbox("Channel", list(llm.CHANNELS), format_func=llm.CHANNELS.get)
            c3, c4, c5 = st.columns(3)
            freq = c3.selectbox(
                "Timing", ["weekly", "every_n_days", "daily"],
                format_func={"weekly": "Weekly", "every_n_days": "Every N days", "daily": "Daily"}.get,
            )
            weekday = c4.selectbox("Weekday (weekly)", range(7), format_func=lambda i: schedule.WEEKDAYS[i])
            interval = c4.number_input("N (every N days)", 1, 60, 3)
            hour = c5.selectbox("Time", range(24), index=8, format_func=lambda h: f"{h:02d}:00")
            if st.form_submit_button("Save automation", type="primary"):
                save_sub(p, {
                    "topics": topics_m, "format": fmt, "channel": channel, "freq_type": freq,
                    "weekday": int(weekday) if freq == "weekly" else None,
                    "interval_days": int(interval) if freq == "every_n_days" else None,
                    "hour": int(hour),
                })

    st.divider()
    st.subheader("Your automations")
    try:
        subs, last = automation_data(p["email"])
    except Exception as exc:
        st.error(f"Storage is not reachable: {exc}")
        return
    if not subs:
        st.write("Nothing set up yet. Add your first automation above.")
        return
    hot = is_hot(subs, last)
    st.fragment(run_every=3 if hot else 30)(automation_list)(p, hot)
    st.markdown(
        "<p class='rm-note'>Scheduled deliveries are checked every 10 minutes, so they arrive within about 10 minutes of the chosen time. If Telegram is not connected, Telegram briefings arrive by email instead.</p>",
        unsafe_allow_html=True,
    )


def show_piece(sub: dict, piece: dict):
    if sub["format"] == "linkedin":
        st.code(piece["body"], language=None, wrap_lines=True)
        st.link_button("Open in LinkedIn", channels.linkedin_share_url(piece["body"]))
    else:
        st.markdown(piece["body"])
    st.markdown("**References (APA 7)**")
    for s in piece["sources"]:
        st.markdown(s["apa_md"])
    if sub["format"] != "linkedin":
        from core import brief

        text = brief.share_text(piece["brief"]) if piece.get("brief") else piece["body"][:280]
        share_row(piece["title"], text, channels.briefing_url(piece.get("delivery_id", "")),
                  f"piece_{piece.get('delivery_id') or id(piece)}", {**piece, "topics": sub.get("topics") or []}, sub["format"])
    pipeline_panel(piece.get("trace"), "How this briefing was built")


# ------------------------------------------------------------------ page: claim check
VERDICT_BADGE = {
    "supported": ":green-badge[:material/check_circle: Supported]",
    "contradicted": ":red-badge[:material/cancel: Contradicted]",
    "mixed": ":orange-badge[:material/balance: Mixed evidence]",
    "no_evidence": ":gray-badge[:material/search_off: No evidence in dataset]",
}
CLAIM_EXAMPLES = [
    "Offering fewer product variants increases sales.",
    "Shoppers notice when package sizes shrink.",
    "Nudges in the store reliably make baskets healthier.",
    "Influencer reach matters more than credibility.",
]


def claim_body():
    selected = st.multiselect("Limit to topics (optional)", kb.topics(), placeholder="All topics", key="claim_topics")
    cols = st.columns(len(CLAIM_EXAMPLES))
    for col, ex in zip(cols, CLAIM_EXAMPLES):
        if col.button(ex, width="stretch", key=f"claim_ex_{ex}"):
            st.session_state.claim_text = ex
    with st.form("claim_form"):
        claim = st.text_area("Your assumption", key="claim_text", height=90,
                             placeholder="e.g. Loyalty points mainly work because of the discount.")
        go = st.form_submit_button("Check against the evidence", type="primary")
    if go and claim.strip():
        pool = kb.by_topics(selected)
        trace = {"topics": selected or ["All topics"], "channel": "In the app (claim check)"}
        try:
            with st.spinner(f"Checking against {len(pool)} peer reviewed articles"):
                result = llm.check_claim(claim.strip(), pool, trace)
        except Exception as exc:
            st.error(f"The check could not be completed: {exc}")
            return
        record = {"claim": claim.strip(), "result": result, "trace": trace}
        try:
            text = f"Verdict: {llm.VERDICTS[result['verdict']]}. {result['summary']}"
            record["interaction_id"] = store.log_interaction({
                "email": st.session_state.profile.get("email"), "kind": "claim", "question": claim.strip(),
                "answer": text, "cited_ids": result["ids"], "topics": selected or feedback.topics_of(result["ids"]),
                "model": trace.get("model") or llm.model_name(), "latency_ms": trace.get("latency_ms"),
                "answer_words": len(text.split()), "n_citations": len(result["ids"]),
                "not_covered": result["verdict"] == "no_evidence",
            })
        except Exception:
            pass
        st.session_state.claim_result = record
    record = st.session_state.get("claim_result")
    if not record:
        return
    r = record["result"]
    lookup = kb.by_id()
    st.divider()
    st.markdown(f"#### “{record['claim']}”")
    st.markdown(VERDICT_BADGE[r["verdict"]])
    st.markdown(r["summary"])
    if r["verdict"] != "no_evidence":
        c1, c2 = st.columns(2)
        with c1:
            st.markdown("**:material/thumb_up: Evidence for**")
            for e in r["evidence"] or []:
                st.markdown(f"- {e['finding']} ({kb.intext(lookup[e['id']])})")
            if not r["evidence"]:
                st.caption("No supporting study in the dataset.")
        with c2:
            st.markdown("**:material/thumb_down: Evidence against or limits**")
            for e in r["counter_evidence"] or []:
                st.markdown(f"- {e['finding']} ({kb.intext(lookup[e['id']])})")
            if not r["counter_evidence"]:
                st.caption("No contradicting study in the dataset.")
        if r.get("for_business") or r.get("for_rewe"):
            st.markdown(f'<div class="rm-hypothesis"><b>For marketing practice · hypothesis</b><br>{html.escape(r.get("for_business") or r.get("for_rewe"))}</div>',
                        unsafe_allow_html=True)
        with st.expander(f":material/menu_book: Evidence · {len(r['ids'])} peer reviewed source{'s' if len(r['ids']) != 1 else ''} (APA 7)"):
            source_list(r["ids"])
    else:
        st.caption("RetailMind does not fill gaps with general knowledge. The question is listed as a knowledge gap under Analytics.")
    st.caption(":material/auto_awesome: Written by AI from the sources above. Check them before you act on it.")
    pipeline_panel(record["trace"], "How this check was built")
    if record.get("interaction_id"):
        rating_widget(record, "claim")


# ------------------------------------------------------------------ rating
STARS = {5: "★★★★★", 4: "★★★★☆", 3: "★★★☆☆", 2: "★★☆☆☆", 1: "★☆☆☆☆"}


def rating_widget(item: dict, key: str):
    """item needs 'interaction_id'; stores the rating in the item after submitting."""
    if item.get("rated"):
        st.caption(f"Your rating: {STARS[item['rated']]}  ·  thank you, it helps improve RetailMind.")
        return
    with st.expander("Rate this answer"):
        with st.form(f"rate_{key}"):
            stars = st.radio("Overall", [5, 4, 3, 2, 1], index=None, format_func=STARS.get, horizontal=True)
            tags = st.multiselect("What stands out?", feedback.TAGS)
            comment = st.text_input("Comment (optional)")
            if st.form_submit_button("Submit rating"):
                if not stars:
                    st.error("Please choose a star rating.")
                    return
                try:
                    store.update_interaction(item["interaction_id"], {"rating": stars, "tags": tags, "comment": comment.strip()})
                    item["rated"] = stars
                    st.rerun()
                except Exception as exc:
                    st.error(f"Could not save the rating: {exc}")


# ------------------------------------------------------------------ page: analytics
def bar(df: pd.DataFrame, x: str, y: str, horizontal: bool = False):
    st.bar_chart(df, x=x, y=y, horizontal=horizontal, height=260)


def page_analytics():
    header("Analytics", "How good are the answers, what do readers want, and what does the system learn from it. "
                        "Covers chat answers and scheduled briefings of all users.")
    try:
        rows = store.list_interactions(1000)
    except Exception as exc:
        st.error(f"Analytics data is not available: {exc}")
        st.info("If the message mentions 'interactions', run supabase_analytics.sql once in the Supabase SQL Editor.")
        return
    if not rows:
        st.info("No answers yet. Ask a question under **Ask the research** or send a briefing, then rate it.")
        return
    df = pd.DataFrame(rows)
    for col in ["kind", "question", "answer", "comment", "format", "channel", "rating", "auto_score", "n_citations",
                "answer_words", "latency_ms", "not_covered", "tags", "cited_ids", "topics", "auto_reason"]:
        if col not in df.columns:
            df[col] = None  # older or unrated rows may lack a field
    for col in ["rating", "auto_score", "n_citations", "answer_words", "latency_ms"]:
        df[col] = pd.to_numeric(df.get(col), errors="coerce")
    df["created"] = pd.to_datetime(df["created_at"], utc=True).dt.tz_convert(schedule.TZ)
    for col in ["tags", "cited_ids", "topics"]:
        df[col] = df[col].apply(lambda v: v if isinstance(v, list) else [])
    df["not_covered"] = df["not_covered"].fillna(False).astype(bool)
    rated = df[df["rating"].notna()]

    k = st.columns(6)
    k[0].metric("Answers and claim checks", int(df["kind"].isin(["chat", "claim"]).sum()))
    k[1].metric("Briefings sent", int((df["kind"] == "delivery").sum()))
    k[2].metric("Rated", f"{len(rated) / len(df):.0%}")
    k[3].metric("Reader rating", f"{rated['rating'].mean():.1f} / 5" if len(rated) else "n/a")
    k[4].metric("Groundedness (auto)", f"{df['auto_score'].mean():.1f} / 5" if df["auto_score"].notna().any() else "n/a")
    k[5].metric("Knowledge gaps", int(df["not_covered"].sum() + (rated["rating"] <= 2).sum()))

    tab_q, tab_u, tab_l, tab_e = st.tabs(["Quality", "Usage", "Learning loop", "Automatic check & export"])

    with tab_q:
        c1, c2 = st.columns(2)
        with c1:
            st.markdown("**Reader ratings**")
            if len(rated):
                dist = rated["rating"].astype(int).value_counts().reindex([1, 2, 3, 4, 5], fill_value=0)
                bar(pd.DataFrame({"Stars": [STARS[i] for i in dist.index], "Answers": dist.values}), "Stars", "Answers")
            else:
                st.caption("No ratings yet.")
        with c2:
            st.markdown("**What readers point out**")
            tags = pd.Series([t for ts in rated["tags"] for t in ts]).value_counts()
            if len(tags):
                bar(pd.DataFrame({"Tag": tags.index, "Mentions": tags.values}), "Tag", "Mentions", horizontal=True)
            else:
                st.caption("No tags yet.")
        st.markdown("**Rating by topic**")
        topic_rows = [(t, r["rating"]) for _, r in rated.iterrows() for t in (r["topics"] or ["(no topic)"])]
        if topic_rows:
            tdf = pd.DataFrame(topic_rows, columns=["Topic", "Rating"]).groupby("Topic")["Rating"].agg(["mean", "count"])
            tdf = tdf.rename(columns={"mean": "Average rating", "count": "Rated answers"}).sort_values("Average rating")
            st.dataframe(tdf.style.format({"Average rating": "{:.1f}"}), width="stretch")
        st.markdown("**Latest comments**")
        comments = rated[rated["comment"].fillna("") != ""][["created", "kind", "rating", "comment"]].head(10)
        if len(comments):
            comments = comments.assign(created=comments["created"].dt.strftime("%d %b, %H:%M"),
                                       rating=comments["rating"].astype(int).map(STARS))
            st.dataframe(comments, hide_index=True, width="stretch")
        else:
            st.caption("No comments yet.")

    with tab_u:
        c1, c2 = st.columns(2)
        with c1:
            st.markdown("**Answers and briefings per day**")
            per_day = df.groupby(df["created"].dt.date).size()
            bar(pd.DataFrame({"Day": per_day.index.astype(str), "Count": per_day.values}), "Day", "Count")
        with c2:
            st.markdown("**Most cited articles**")
            cited = pd.Series([i for ids in df["cited_ids"] for i in ids]).value_counts().head(10)
            if len(cited):
                lookup = kb.by_id()
                labels = [f"{i} {kb.intext(lookup[i])}" if i in lookup else i for i in cited.index]
                bar(pd.DataFrame({"Article": labels, "Citations": cited.values}), "Article", "Citations", horizontal=True)
        c3, c4 = st.columns(2)
        with c3:
            st.markdown("**Topics asked about**")
            topics = pd.Series([t for ts in df["topics"] for t in ts]).value_counts()
            if len(topics):
                bar(pd.DataFrame({"Topic": topics.index, "Answers": topics.values}), "Topic", "Answers", horizontal=True)
        with c4:
            st.markdown("**Briefings by format and channel**")
            d = df[df["kind"] == "delivery"]
            if len(d):
                combo = (d["format"].map(llm.FORMATS).fillna(d["format"]) + " via " + d["channel"].map(llm.CHANNELS).fillna(d["channel"])).value_counts()
                bar(pd.DataFrame({"Briefing": combo.index, "Sent": combo.values}), "Briefing", "Sent", horizontal=True)
            else:
                st.caption("No briefings yet.")
        chats = df[df["kind"] == "chat"]
        if len(chats):
            m = st.columns(3)
            m[0].metric("Median response time", f"{chats['latency_ms'].median() / 1000:.1f} s" if chats["latency_ms"].notna().any() else "n/a")
            m[1].metric("Citations per answer", f"{chats['n_citations'].mean():.1f}")
            m[2].metric("Words per answer", f"{chats['answer_words'].mean():.0f}")

    with tab_l:
        guidance = feedback.learned_guidance(rows)
        st.markdown(
            "The language model is not retrained. RetailMind learns from your ratings in three ways, "
            "and this tab shows exactly what it uses right now."
        )
        st.markdown(f"**1. Style rules from repeated feedback** (from {guidance['n_rated']} rated answers)")
        if guidance["rules"]:
            for r in guidance["rules"]:
                st.markdown(f"- {r}")
        else:
            st.caption("A rule appears once readers give the same feedback tag at least twice.")
        st.markdown("**2. Highly rated answers used as examples**")
        if guidance["examples"]:
            for ex in guidance["examples"]:
                with st.expander(f"{STARS[int(ex['rating'])]}  {ex['question']}"):
                    st.markdown(ex["answer"])
        else:
            st.caption("Answers rated 4 or 5 stars without critical tags become examples for future answers.")
        st.markdown("**3. Knowledge gaps for the team**")
        gaps = df[(df["not_covered"]) | (df["rating"] <= 2)]
        if len(gaps):
            show = gaps[["created", "kind", "question", "rating", "comment"]].copy()
            show["created"] = show["created"].dt.strftime("%d %b, %H:%M")
            show["rating"] = show["rating"].map(lambda v: STARS.get(int(v), "") if pd.notna(v) else "not covered")
            st.dataframe(show, hide_index=True, width="stretch")
            st.caption("Add peer reviewed articles on these questions to the knowledge base to close the gaps.")
        else:
            st.caption("No gaps found yet.")

    with tab_e:
        st.markdown(
            "**Automatic groundedness check.** A second model run compares each answer with the article summaries "
            "it cites and scores from 1 (unsupported) to 5 (fully supported, hypotheses marked)."
        )
        todo = [r for r in rows if r.get("auto_score") in (None, "") and r.get("answer")][:10]
        if st.button(f"Check the {len(todo)} latest unchecked answers", disabled=not todo, type="primary"):
            done = 0
            with st.spinner("Checking answers"):
                for r in todo:
                    try:
                        result = feedback.auto_evaluate(r, llm.ask)
                        store.update_interaction(r["id"], result)
                        done += 1
                    except Exception as exc:
                        st.warning(f"One answer could not be checked: {exc}")
            st.success(f"{done} answers checked.")
            st.rerun()
        scored = df[df["auto_score"].notna()]
        if len(scored):
            dist = scored["auto_score"].astype(int).value_counts().reindex([1, 2, 3, 4, 5], fill_value=0)
            bar(pd.DataFrame({"Score": [str(i) for i in dist.index], "Answers": dist.values}), "Score", "Answers")
            low = scored[scored["auto_score"] <= 3][["question", "auto_score", "auto_reason"]].head(10)
            if len(low):
                st.markdown("**Answers with weak grounding**")
                st.dataframe(low, hide_index=True, width="stretch")
        st.divider()
        st.markdown(
            "**Export.** Rated answers in the chat-message JSONL format that evaluation tools and fine-tuning "
            "services expect, plus all data as CSV."
        )
        c1, c2 = st.columns(2)
        jsonl = feedback.export_jsonl(rows)
        c1.download_button("Download rated answers (JSONL)", jsonl or "", file_name="retailmind_rated_answers.jsonl",
                           mime="application/jsonl", disabled=not jsonl, width="stretch")
        csv = df.drop(columns=["created", "email"], errors="ignore").to_csv(index=False)
        c2.download_button("Download all interactions (CSV)", csv, file_name="retailmind_interactions.csv",
                           mime="text/csv", width="stretch")
        st.caption("Email addresses are left out of both exports.")


# ------------------------------------------------------------------ page: knowledge base
SRC_KEYS = ["title", "authors", "year", "journal", "volume", "issue", "pages", "doi", "topic", "mechanism", "findings",
            "method", "limitations", "relevance"]
NEW_TOPIC = "New topic ..."


def load_draft(draft: dict, origin: str, note: str = ""):
    """Puts a draft into the editor fields."""
    for k in SRC_KEYS:
        st.session_state[f"src_{k}"] = str(draft.get(k) or "")
    topic = st.session_state["src_topic"]
    st.session_state["src_topic_pick"] = topic if topic in kb.topics() else (NEW_TOPIC if topic else kb.topics()[0])
    st.session_state["src_topic_new"] = "" if topic in kb.topics() else topic
    st.session_state["src_draft"] = {"origin": origin, "note": note, "type": draft.get("type", ""),
                                     "peer_reviewed": draft.get("peer_reviewed", ""),
                                     "peer_review_note": draft.get("peer_review_note", "")}
    st.session_state.pop("src_confirm", None)


def clear_source_state():
    for k in list(st.session_state):
        if k.startswith("src_") and k not in ("src_open", "src_mode"):
            del st.session_state[k]


def add_source_panel():
    from core import sources

    modes = {"pdf": ":material/upload_file: Upload PDF", "find": ":material/search: Find by DOI or title",
             "manual": ":material/edit_note: Enter manually"}
    mode = st.segmented_control("How do you want to add it?", list(modes), format_func=modes.get, key="src_mode") or "pdf"
    if mode == "pdf":
        st.caption("Drag the article PDF here. RetailMind reads it, finds the DOI, fetches the reference from Crossref "
                   "and lets Claude draft the summary. The PDF itself is not stored.")
        up = st.file_uploader("Article PDF", type=["pdf"], label_visibility="collapsed")
        if up is not None and st.button("Read the PDF", type="primary", icon=":material/auto_awesome:"):
            with st.spinner("Reading the article and drafting the entry ..."):
                try:
                    text = sources.pdf_text(up.getvalue())
                    if len(text) < 500:
                        raise RuntimeError("This PDF has no readable text (probably a scan). Use Find by DOI or Enter manually.")
                    doi = sources.find_doi(text)
                    known, note = {}, ""
                    if doi:
                        try:
                            known = sources.lookup_doi(doi)
                            note = f"Reference data from Crossref (DOI {doi})."
                        except Exception as exc:
                            note = f"DOI {doi} found, but Crossref could not be reached ({exc}). Check the reference fields."
                    else:
                        note = "No DOI found in the PDF. Check the reference fields carefully."
                    draft = sources.analyse(text, known)
                    draft["type"] = known.get("type", "")
                    load_draft(draft, "pdf", note + " Summary drafted by Claude from the full text.")
                except Exception as exc:
                    st.error(str(exc))
    elif mode == "find":
        q = st.text_input("DOI or title", placeholder="10.1016/j.jretai.2019.02.004  or  Choice overload in grocery shopping")
        if st.button("Search", icon=":material/search:") and q.strip():
            try:
                if sources.find_doi(q) or q.strip().lower().startswith(("10.", "https://doi.org/")):
                    st.session_state.src_hits = [sources.lookup_doi(sources.find_doi(q) or q.strip())]
                else:
                    st.session_state.src_hits = sources.search(q.strip())
            except Exception as exc:
                st.session_state.src_hits = []
                st.error(f"Search failed: {exc}")
        for n, hit in enumerate(st.session_state.get("src_hits", [])):
            c1, c2 = st.columns([5, 1], vertical_alignment="center")
            c1.markdown(kb.reference(sources.as_article(hit), "md"))
            if c2.button("Use", key=f"hit_{n}", width="stretch"):
                draft, note = dict(hit), "Reference data from Crossref."
                if hit.get("abstract"):
                    with st.spinner("Drafting the summary from the abstract ..."):
                        try:
                            draft = {**sources.analyse(hit["abstract"], hit), "type": hit.get("type", "")}
                            note += " Summary drafted by Claude from the abstract only: check it against the full text."
                        except Exception as exc:
                            note += f" Summary could not be drafted ({exc})."
                else:
                    note += " Crossref has no abstract: write the summary yourself or upload the PDF."
                load_draft(draft, "search", note)
                st.session_state.src_hits = []
                st.rerun()
    else:
        st.caption("Type the reference data and the summary yourself. The APA 7 reference is built while you type.")
        if st.button("Start an empty entry", icon=":material/edit_note:"):
            load_draft({"topic": kb.topics()[0]}, "manual")
            st.rerun()

    meta = st.session_state.get("src_draft")
    if not meta:
        return
    st.divider()
    st.markdown("#### Review and save")
    if meta.get("note"):
        st.info(meta["note"])
    st.text_input("Authors", key="src_authors", help="Surname, initials; separated by semicolons. Example: Smith, J. A.; Lee, K.")
    c1, c2 = st.columns([1, 3])
    c1.text_input("Year", key="src_year")
    c2.text_input("Journal", key="src_journal")
    st.text_input("Title", key="src_title")
    c1, c2, c3, c4 = st.columns([1, 1, 1.4, 2.6])
    c1.text_input("Volume", key="src_volume")
    c2.text_input("Issue", key="src_issue")
    c3.text_input("Pages", key="src_pages", help="12–34 or Article 1234")
    c4.text_input("DOI", key="src_doi")
    draft = {k: st.session_state.get(f"src_{k}", "") for k in SRC_KEYS}
    st.markdown("**APA 7 preview**")
    st.markdown(f'<div class="rm-hypothesis" style="border-style:solid">{kb.reference(sources.preview(draft), "html")}</div>',
                unsafe_allow_html=True)
    c1, c2 = st.columns(2)
    pick = c1.selectbox("Topic", kb.topics() + [NEW_TOPIC], key="src_topic_pick")
    new_topic = c2.text_input("New topic name", key="src_topic_new", disabled=pick != NEW_TOPIC,
                              placeholder="Mechanism & marketing field, e.g. Scarcity Effects & Promotions")
    draft["topic"] = new_topic.strip() if pick == NEW_TOPIC else pick
    st.text_input("Mechanism", key="src_mechanism")
    st.text_area("Key findings", key="src_findings", height=110)
    st.text_area("Method and sample", key="src_method", height=80)
    st.text_area("Limitations", key="src_limitations", height=80)
    st.text_area("Practical relevance (hypothesis)", key="src_relevance", height=80)
    draft.update({k: st.session_state.get(f"src_{k}", "") for k in ("mechanism", "findings", "method", "limitations", "relevance")})
    if meta.get("peer_reviewed") in ("no", "unclear") and meta.get("peer_review_note"):
        st.caption(f":material/info: {meta['peer_review_note']}")
    st.caption(":material/verified: When you add it, the system checks the DOI against Crossref (journal article, title, "
               "first author, year). If everything matches, the source is accepted right away and used in answers and briefings.")
    c1, c2, _ = st.columns([1.2, 1, 2])
    if c1.button("Check and add", type="primary", icon=":material/library_add:"):
        issues = sources.problems(draft)
        dup = kb.find_duplicate(draft["doi"], draft["title"])
        if dup:
            issues.append(f"This article is already in the knowledge base as {dup['id']}.")
        check = {}
        if not issues:
            with st.spinner("Checking the source against Crossref ..."):
                check = sources.verify(draft)
            issues = check["problems"]
            if not issues:
                with st.spinner("Checking that it is consumer psychology research ..."):
                    try:
                        scope = sources.scope_check(draft)
                    except Exception as exc:
                        scope = {"in_scope": False, "reason": f"The topic check failed ({exc}). Please try again."}
                if not scope["in_scope"]:
                    issues = [f"This does not look like consumer psychology research for marketing: {scope['reason']}"]
        if issues:
            st.error("**Not added yet:**  \n" + "  \n".join(issues))
        else:
            p = st.session_state.get("profile") or {}
            new_id = kb.next_id()
            data = sources.as_article(draft, new_id)
            data.pop("checked", None)
            data["verified"] = True
            data["scope_checked"] = True
            who = p.get("name") or p.get("email") or "the team"
            data["checked_by"] = f"Added in the app by {who}; checked automatically on {date.today():%d.%m.%Y}: {check['checked']}"
            try:
                store.add_article(new_id, {k: v for k, v in data.items() if k != "id"}, p.get("email", ""))
                kb.refresh()
                clear_source_state()
                st.session_state.src_saved = f"{new_id} passed the check and is now part of the knowledge base. It is used in answers and briefings from now on."
                st.rerun()
            except Exception as exc:
                st.error(str(exc))
    if c2.button("Discard"):
        clear_source_state()
        st.rerun()


def verify_open_sources():
    """Sources added before the automatic check: run the same Crossref check once and accept those that pass."""
    from core import sources

    if st.session_state.get("kb_verified_once"):
        return
    st.session_state.kb_verified_once = True
    try:
        kb.compact_ids()  # close gaps left by sources removed earlier
    except Exception:
        pass
    try:
        scope_rows = [r for r in store.list_articles() if not r.get("scope_checked")]
    except Exception:
        scope_rows = []
    if scope_rows:
        with st.spinner(f"Checking that {len(scope_rows)} added source{'s' if len(scope_rows) != 1 else ''} fit consumer psychology ..."):
            for r in scope_rows:
                try:
                    scope = sources.scope_check(r)
                except Exception:
                    continue  # try again next time
                data = {k: v for k, v in r.items() if k not in ("id", "added_by", "added_at", "source")}
                data["scope_checked"] = True
                if not scope["in_scope"]:
                    data["verified"] = False
                    data["check_failed"] = True
                    base = re.sub(r";.*$", "", data.get("checked_by") or f"Added in the app by {r.get('added_by') or 'the team'}")
                    data["checked_by"] = f"{base}; automatic check failed: Not consumer psychology research for marketing. {scope['reason']}"
                try:
                    store.update_article(r["id"], data)
                except Exception:
                    break
        kb.refresh()
    try:
        rows = [r for r in store.list_articles() if str(r.get("verified")).lower() != "true" and not r.get("check_failed")]
    except Exception:
        return
    if not rows:
        return
    with st.spinner(f"Checking {len(rows)} added source{'s' if len(rows) != 1 else ''} against Crossref ..."):
        for r in rows:
            data = {k: v for k, v in r.items() if k not in ("id", "added_by", "added_at", "source")}
            result = sources.verify(r)
            if any("could not be reached" in x for x in result["problems"]):
                continue  # try again next time
            base = re.sub(r";? ?team check open$", "", data.get("checked_by") or f"Added in the app by {r.get('added_by') or 'the team'}")
            if result["ok"]:
                data["verified"] = True
                data["checked_by"] = f"{base}; checked automatically on {date.today():%d.%m.%Y}: {result['checked']}"
            else:
                data["check_failed"] = True
                data["checked_by"] = f"{base}; automatic check failed: {' '.join(result['problems'])}"
            try:
                store.update_article(r["id"], data)
            except Exception:
                return
    kb.refresh()


def page_kb():
    header("Knowledge base", "The fixed foundation of every answer and every delivery: peer reviewed journal articles only.")
    migrate_topics_once()
    verify_open_sources()
    items = kb.articles()
    open_items = [a for a in kb.all_articles() if not a["checked"]]
    c1, c2, c3 = st.columns(3)
    c1.metric("Peer reviewed articles in use", len(items))
    c2.metric("Topics", len(kb.topics()))
    c3.metric("Checked", f"{sum(a['checked'] for a in items)} of {len(items)}")
    if open_items:
        with st.container(border=True):
            st.markdown(f":orange[:material/block:] **Not accepted: {len(open_items)}**  \n"
                        ":gray[These sources did not pass the checks. RetailMind does not use them in answers or briefings.]")
            for a in open_items:
                why = re.sub(r"^.*?automatic check failed:\s*", "", a.get("checked_by") or "")
                c_text, c_btn = st.columns([6, 1], vertical_alignment="center")
                c_text.markdown(f"**{a['id']}** · {html.escape(kb.reference(a))}  \n"
                                f":gray[{html.escape(why or 'No DOI could be checked yet.')}]")
                if c_btn.button("Remove", key=f"rm_open_{a['id']}", icon=":material/delete:"):
                    store.delete_article(a["id"])
                    kb.refresh()
                    moved = kb.compact_ids()
                    st.session_state.src_saved = f"{a['id']} was removed." + (
                        f" The sources after it moved up one number each ({moved} renumbered)." if moved else "")
                    st.rerun()
            st.caption("If a source is right but its details were wrong, remove it and add it again with the correct DOI.")
    if "src_saved" in st.session_state:
        st.success(st.session_state.pop("src_saved"))
    own = [t for t in kb.topics() if t not in kb.fixed_topics()]
    if own:
        with st.popover("Rename a topic", icon=":material/edit:"):
            st.caption("For topics created in the app. Name them after the psychological mechanism and the marketing field, "
                       "e.g. *Price Perception & Promotions* or *Social Influence & Influencers*.")
            old = st.selectbox("Topic", own, key="topic_old")
            new = st.text_input("New name", key="topic_new")
            if st.button("Rename", type="primary", disabled=not new.strip()):
                if new.strip() in kb.topics():
                    st.error("A topic with this name already exists.")
                else:
                    n = kb.rename_topic(old, new.strip())
                    st.session_state.src_saved = f"Renamed “{old}” to “{new.strip()}” ({n} source{'s' if n != 1 else ''}); automations follow."
                    st.rerun()
    if st.toggle(":material/library_add: Add a source", key="src_open"):
        with st.container(border=True):
            add_source_panel()
    selected = st.multiselect("Topic", kb.topics(), placeholder="All topics")
    for a in sorted(kb.by_topics(selected), key=lambda x: x["id"]):
        with st.expander(f"{a['id']}  ·  {kb.short_cite(a)}  ·  {a['title']}"):
            if a.get("source") == "app":
                check = (":green-badge[:material/verified: Checked against Crossref]" if a["checked"]
                         else ":orange-badge[:material/help: Check failed, see note]")
            else:
                check = ":green-badge[:material/verified: Read from source]" if a["checked"] else ":orange-badge[:material/help: Not yet verified]"
            added = "  :blue-badge[:material/library_add: Added in the app]" if a.get("source") == "app" else ""
            st.markdown(f":gray-badge[{a['topic']}] {check}{added}")
            st.markdown(f"**Mechanism:** {a['mechanism']}")
            st.markdown(f"**Key findings:** {a['findings']}")
            st.markdown(f"**Method and sample:** {a['method']}")
            st.markdown(f"**Limitations:** {a['limitations']}")
            st.markdown(f"**Practical relevance (hypothesis):** {a['relevance']}")
            st.markdown(f"**Reference (APA 7):** {kb.reference(a, 'md')}")
            if a.get("url"):
                st.caption(f"Accessed via: {a['url']}")
            if a.get("source") == "app":
                st.caption(a.get("checked_by", ""))
                with st.popover("Remove", icon=":material/delete:"):
                    st.write(f"Remove {a['id']} from the knowledge base? The sources after it move up one number.")
                    if st.button("Yes, remove", key=f"rm_{a['id']}", type="primary"):
                        try:
                            store.delete_article(a["id"])
                            kb.refresh()
                            moved = kb.compact_ids()
                            st.session_state.src_saved = (f"{a['id']} was removed." + (
                                f" The sources after it moved up one number each ({moved} renumbered)." if moved else ""))
                            st.rerun()
                        except Exception as exc:
                            st.error(str(exc))
    st.divider()
    st.subheader("Bibliography (APA 7)")
    ordered = kb.ordered()
    for a in ordered:
        st.markdown(f"**{a['id']}** {kb.reference(a, 'md')}")
    with st.expander("Copy as plain text (for the pitch deck backup slides)"):
        st.code("\n\n".join(f"{a['id']} {kb.reference(a)}" for a in ordered), language=None, wrap_lines=True)


# ------------------------------------------------------------------ page: log
def page_log():
    p = need_profile()
    header("Delivery log", "Everything that was sent to you, scheduled or by hand.")
    try:
        rows = store.list_deliveries(p["email"])
    except Exception as exc:
        st.error(f"Storage is not reachable: {exc}")
        return
    if not rows:
        st.write("No deliveries yet.")
        return
    for d in rows:
        ok = d["status"] == "sent"
        label = {"sent": "Sent", "running": "Running"}.get(d["status"], "Failed")
        title = (f"{label}  ·  {schedule.local_str(d['created_at'])}  ·  "
                 f"{llm.FORMATS.get(d['format'], d['format'])} via {llm.CHANNELS.get(d['channel'], d['channel'])}"
                 f"  ·  {d.get('trigger', '')}")
        with st.expander(title):
            st.caption(d.get("detail", ""))
            if d.get("content"):
                st.markdown(d["content"])
                if ok and d.get("format") != "linkedin":
                    first = next((ln.lstrip("# ").strip() for ln in d["content"].splitlines() if ln.strip()), "")
                    share_row(llm.FORMATS.get(d["format"], "Briefing"), first, channels.briefing_url(d["id"]), f"log_{d['id']}")
                if ok:
                    rate_delivery(d)


def rate_delivery(d: dict):
    """Briefings are logged as interactions when sent; find that record and rate it."""
    key = f"delivery_rating_{d['id']}"
    item = st.session_state.setdefault(key, {})
    if "interaction_id" not in item:
        match = None
        try:
            for r in store.list_interactions(300):
                answer = r.get("answer") or ""
                if r.get("kind") == "delivery" and answer and (d.get("content") or "").startswith(answer):
                    match = r
                    break
        except Exception:
            pass
        item["interaction_id"] = match["id"] if match else None
        item["trace"] = trace_from_record(match) if match else None
        if match and match.get("rating"):
            item["rated"] = int(match["rating"])
    pipeline_panel(item.get("trace"), "How this briefing was built")
    if item.get("interaction_id"):
        rating_widget(item, key)


# ------------------------------------------------------------------ page: system check
def page_check():
    header("System check", "Shows which connections are set up and lets you test each one.")
    p = st.session_state.profile

    def row(label, ok, detail):
        c1, c2 = st.columns([1, 3])
        c1.markdown(f"**{label}**")
        c2.markdown(f"{':green-badge[:material/check: Ready]' if ok else ':red-badge[:material/close: Missing]'} {detail}")

    row("Knowledge base", True, f"{len(kb.articles())} articles in {len(kb.topics())} topics")
    row("Language model", config.has("ANTHROPIC_API_KEY"),
        f"Model: {config.get('ANTHROPIC_MODEL', config.DEFAULT_MODEL)}" if config.has("ANTHROPIC_API_KEY") else "ANTHROPIC_API_KEY missing")
    row("Storage", store.backend() == "supabase",
        "Supabase configured" if store.backend() == "supabase" else "Supabase not configured. Automations only live on this computer and the scheduler cannot see them.")
    row("Email", config.has("SMTP_USER", "SMTP_PASSWORD"),
        f"Sender: {config.get('SMTP_USER')}" if config.has("SMTP_USER", "SMTP_PASSWORD") else "SMTP_USER / SMTP_PASSWORD missing")
    row("Microsoft Teams", True, "No app secret needed. Each person connects their own channel in the sidebar"
        + (" (you are connected)." if p.get("teams") else "."))
    row("Telegram", config.has("TELEGRAM_BOT_TOKEN"),
        "Bot token set" + (" and your chat is connected" if p.get("telegram") else ", your chat is not connected yet")
        if config.has("TELEGRAM_BOT_TOKEN") else "TELEGRAM_BOT_TOKEN missing")

    st.divider()
    st.subheader("Live tests")
    c1, c2, c3, c4 = st.columns(4)
    if c1.button("Test language model", width="stretch"):
        try:
            st.success("Model answered: " + llm.ask("Reply with the single word READY.", [{"role": "user", "content": "Status?"}], 300))
        except Exception as exc:
            st.error(str(exc))
    if c2.button("Test storage", width="stretch"):
        try:
            st.success(store.ping())
        except Exception as exc:
            st.error(str(exc))
    if c3.button("Send test email", width="stretch", disabled=not p["email"]):
        try:
            st.success(channels.send_email(p["email"], "RetailMind AI | Test", "Email delivery works."))
        except Exception as exc:
            st.error(str(exc))
    if c4.button("Send test Telegram", width="stretch", disabled=not p.get("telegram")):
        try:
            st.success(channels.send_telegram(p["telegram"], "*RetailMind AI*\nTelegram delivery works."))
        except Exception as exc:
            st.error(str(exc))
    if not p["email"]:
        st.caption("Save your profile in the sidebar to enable the email test, then connect Telegram there.")

    t1, _ = st.columns([1, 3])
    if t1.button("Send test to Teams", width="stretch", disabled=not p.get("teams")):
        try:
            st.success(channels.send_teams(p["teams"], channels.teams_test_card()))
        except Exception as exc:
            st.error(str(exc))

    st.divider()
    st.subheader("Connect Microsoft Teams")
    st.markdown(TEAMS_STEPS)
    st.divider()
    st.subheader("Connect your Telegram")
    st.markdown("Save your profile in the sidebar first. The QR code, the button and your personal code are "
                "shown there under **Telegram**. Each person connects once; the connection is stored with their automations.")
    try:
        bot = channels.bot_username() if config.has("TELEGRAM_BOT_TOKEN") else "the RetailMind bot"
    except Exception:
        bot = "the RetailMind bot"
    st.markdown(TELEGRAM_STEPS.format(bot=bot))


# ------------------------------------------------------------------ page: workflow
def page_workflow():
    from core import workflow

    header("Workflow", "The backend as a flow: every step, the tool behind it and what happened in a real run. "
           "Click a step for details or replay a run.")
    names = {k: v["title"] for k, v in workflow.WORKFLOWS.items()}
    choice = st.segmented_control("Workflow", list(names), format_func=names.get, default="briefing",
                                  label_visibility="collapsed") or "briefing"
    st.caption(workflow.WORKFLOWS[choice]["lead"])
    try:
        interactions, deliveries, subs = store.list_interactions(300), store.all_deliveries(300), store.all_subscriptions()
    except Exception:
        interactions, deliveries, subs = [], [], []
        st.info("Live numbers are not available right now. The flow is shown with example values.")
    runs = workflow.runs(choice, interactions, deliveries)
    if runs:
        pick = st.selectbox("Run to replay", range(len(runs)), format_func=lambda i: workflow.run_label(runs[i]))
        run, title = runs[pick], workflow.run_label(runs[pick])
    else:
        run, title = workflow.EXAMPLE[choice], "Example run (no real run yet)"
    dark = (getattr(st.context.theme, "type", None) or "light").lower() == "dark"
    page = workflow.build_html(choice, workflow.live_stats(interactions, deliveries, subs),
                               workflow.run_values(choice, run), dark, title)
    st.iframe(page, height=730)  # all values in the page are escaped in its script
    st.caption("Grey steps were not used in the selected run. Live labels come from Supabase. "
               "Zoom with the buttons or Ctrl + scroll, drag the canvas to move it.")


# ------------------------------------------------------------------ run
gate()
PAGES = {
    "main": [
        st.Page(page_automations, title="Automations", icon=":material/schedule_send:", url_path="automations", default=True),
        st.Page(page_research, title="Ask the research", icon=":material/forum:", url_path="research"),
    ],
    "control": [
        st.Page(page_analytics, title="Analytics", icon=":material/insights:", url_path="analytics"),
        st.Page(page_kb, title="Knowledge base", icon=":material/menu_book:", url_path="knowledge-base"),
        st.Page(page_log, title="Delivery log", icon=":material/inbox:", url_path="delivery-log"),
        st.Page(page_workflow, title="Workflow", icon=":material/account_tree:", url_path="workflow"),
        st.Page(page_check, title="System check", icon=":material/settings:", url_path="system-check"),
    ],
}


def nav_sidebar(current):
    """Everyday pages on top; the pages for checking the system sit in a collapsed section."""
    with st.sidebar:
        here = getattr(current, "url_path", None)
        active = next((n for n, page in enumerate(PAGES["main"], 1) if page.url_path == here), 0)
        tint = "rgba(224,165,38,.14)" if _DARK else "rgba(31,111,74,.10)"
        st.markdown(f"""<style>
        .st-key-rm_mainnav {{gap: 0 !important; margin-bottom: .35rem;}}
        .st-key-rm_mainnav > [data-testid="stElementContainer"] {{margin: 0 0 .65rem !important;}}
        .st-key-rm_mainnav [data-testid="stPageLink"] {{margin: 0 !important;}}
        .st-key-rm_mainnav a[data-testid="stPageLink-NavLink"] {{border: 1px solid rgba(128,128,128,.38); border-radius: 0;
            padding: .85rem 1rem; gap: .75rem; background: transparent; transition: border-color .15s, background .15s;}}
        .st-key-rm_mainnav a[data-testid="stPageLink-NavLink"]:hover {{border-color: {_ACCENT};}}
        .st-key-rm_mainnav a[data-testid="stPageLink-NavLink"] p {{font: 600 1rem "RM Display", sans-serif !important;
            text-transform: uppercase; letter-spacing: .07em;}}
        .st-key-rm_mainnav [data-testid="stIconMaterial"] {{font-size: 1.35rem !important;}}
        .st-key-rm_mainnav > [data-testid="stElementContainer"]:nth-child({active}) a[data-testid="stPageLink-NavLink"] {{
            border-color: {_ACCENT}; background: {tint}; box-shadow: inset 4px 0 0 {_ACCENT};}}
        </style>""", unsafe_allow_html=True)
        with st.container(key="rm_mainnav"):
            for page in PAGES["main"]:
                st.page_link(page)
        inside = any(here == page.url_path for page in PAGES["control"])
        with st.expander("Behind the scenes", icon=":material/tune:", expanded=inside):
            st.caption("Usage analytics, sources, delivery log, backend workflow and system status.")
            for page in PAGES["control"]:
                st.page_link(page)
        st.divider()


navigation = st.navigation(PAGES["main"] + PAGES["control"], position="hidden")
nav_sidebar(navigation)
profile_sidebar()
navigation.run()
