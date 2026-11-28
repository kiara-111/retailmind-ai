"""Delivery channels: email over SMTP, Telegram over the Bot API, Microsoft Teams over a Workflows webhook,
WhatsApp over the Meta Cloud API, plus share links (Teams, LinkedIn, mail forward)."""
import hashlib
import html
import re
import smtplib
from email.message import EmailMessage
from urllib.parse import quote, urlencode, urlparse

import markdown as md
import requests

from . import config

AI_NOTE = "Written by AI (Claude) from the peer reviewed articles listed above. Check them before you act on it."
DISCLAIMER = "RetailMind AI is a student prototype (CBS International Business School). It is not an official REWE product."


class TelegramNotConnected(RuntimeError):
    """The person has not connected their Telegram chat to the bot yet."""


def linkedin_share_url(text: str) -> str:
    return "https://www.linkedin.com/feed/?shareActive=true&text=" + quote(text)


def briefing_url(delivery_id: str = "") -> str:
    """Public read only page of one briefing (the id is a random UUID). Without an id: the app itself."""
    base = (config.get("APP_URL") or "https://retailmind-ai1.streamlit.app").rstrip("/")
    return f"{base}/?b={delivery_id}" if delivery_id else base


def teams_share_url(link: str, text: str) -> str:
    """Opens Microsoft's 'Share to Teams' page: the person picks a chat or channel and sends it themselves."""
    return "https://teams.microsoft.com/share?" + urlencode({"href": link, "msgText": text[:600], "preview": "true"})


def forward_mail_url(subject: str, text: str, link: str) -> str:
    """Opens a prepared email in the reader's own mail program, ready to forward to the team."""
    body = f"{text}\n\nFull briefing with sources: {link}\n\n(Written by AI from peer reviewed studies, via RetailMind AI.)"
    return "mailto:?" + urlencode({"subject": subject, "body": body[:1800]}, quote_via=quote)


def _wrap(title: str, inner_html: str, manage_url: str = "") -> str:
    manage = f'<p style="margin:0 0 6px"><a href="{manage_url}" style="color:#5F6368">Manage your automations</a></p>' if manage_url else ""
    return f"""<div style="background:#F3F5F2;padding:24px 0;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Helvetica,Arial,sans-serif">
<div style="max-width:640px;margin:0 auto;background:#ffffff;border-radius:8px;overflow:hidden">
<div style="background:#1f2a24;color:#ffffff;padding:18px 28px">
<div style="font-size:12px;letter-spacing:2px;text-transform:uppercase;color:#d9b36c">RetailMind AI</div>
<div style="font-size:19px;font-weight:bold;margin-top:4px">{html.escape(title)}</div></div>
<div style="padding:26px 30px;color:#1B1F1C;font-size:15px;line-height:1.6">{inner_html}</div>
<div style="padding:14px 28px 20px;color:#5F6368;font-size:12px;border-top:1px solid #eee"><p style="margin:0 0 6px">{AI_NOTE}</p>{manage}{DISCLAIMER}</div>
</div></div>"""


def _share_html(title: str, text: str, link: str) -> str:
    btn = ('display:inline-block;margin:0 8px 8px 0;padding:9px 14px;border-radius:6px;font-size:13px;font-weight:600;'
           'text-decoration:none;')
    return (f'<div style="margin:26px 0 0;padding:14px 16px;border-radius:10px;background:#F3F5F2">'
            f'<div style="font-size:11px;letter-spacing:.08em;text-transform:uppercase;color:#5F6368;font-weight:600;'
            f'margin:0 0 8px">Share with your team</div>'
            f'<a href="{html.escape(forward_mail_url("Worth a look: " + title, text, link))}" style="{btn}background:#1F6F4A;color:#fff">Forward to my team</a>'
            f'<a href="{html.escape(teams_share_url(link, text))}" style="{btn}background:#5B5FC7;color:#fff">Share in Teams</a>'
            f'<a href="{html.escape(link)}" style="{btn}background:#fff;color:#1B1F1C;border:1px solid #D5DAD6">Open in browser</a></div>')


def build_email(title: str, body: str, sources: list, fmt: str, brief_data: dict = None, topics: list = None,
                note: str = "", link: str = "") -> tuple:
    """Returns (plain_text, html). With brief_data the new structured layout is used."""
    if brief_data:
        from . import brief

        link = link or briefing_url()
        refs = "\n".join(s["apa"] for s in sources)
        attach = "The meeting one-pager is attached as a PDF for printing.\n\n" if fmt == "onepager" else ""
        plain = (f"{note}{attach}{brief.to_plain(brief_data)}\n\nReferences (APA 7):\n{refs}\n\n"
                 f"Full briefing: {link}\n\n{AI_NOTE}\n{DISCLAIMER}")
        note_html = (f'<p style="margin:0 0 16px;padding:10px 14px;border-radius:8px;background:#F3F5F2;font-size:13px;'
                     f'color:#5F6368">{html.escape(note.strip())}</p>') if note else ""
        if attach:
            note_html += ('<p style="margin:0 0 16px;padding:10px 14px;border-radius:8px;background:#FFF8E8;font-size:13px;'
                          'border:1px dashed #C08A14">The meeting one-pager is attached as a PDF, ready to print or share.</p>')
        inner = note_html + brief.to_email_html(brief_data, topics or [], sources)
        # share box goes before the reference list, which is the last block of the brief HTML
        cut = inner.rfind('<div style="margin:28px 0 0;padding:14px 0 0;border-top')
        share = _share_html(title, brief.share_text(brief_data), link)
        inner = inner[:cut] + share + inner[cut:] if cut > 0 else inner + share
        return plain, _wrap(title, inner, config.get("APP_URL"))
    src_html = "".join(
        f'<li style="margin-bottom:8px">{s["apa_html"]}</li>'
        for s in sources
    )
    src_text = "\n\n".join(s["apa"] for s in sources)
    manage_url = config.get("APP_URL")
    if fmt == "linkedin":
        post_html = html.escape(body).replace("\n", "<br>")
        inner = (
            '<p style="margin-top:0">Your LinkedIn post draft is ready. Read it, adjust it to your voice, then publish.</p>'
            f'<div style="border-left:4px solid #d9b36c;background:#faf7f1;padding:14px 18px;margin:14px 0">{post_html}</div>'
            f'<p><a href="{linkedin_share_url(body)}" style="background:#0a66c2;color:#fff;padding:10px 18px;'
            'border-radius:20px;text-decoration:none;font-weight:bold">Open in LinkedIn</a></p>'
            f'<h4 style="margin-bottom:6px">Based on (APA 7)</h4><ul style="padding-left:18px;font-size:13px;list-style:none">{src_html}</ul>'
        )
        plain = f"{body}\n\nBased on:\n{src_text}\n\n{AI_NOTE}\n{DISCLAIMER}"
    else:
        inner = md.markdown(body) + f'<h4 style="margin-bottom:6px">References (APA 7)</h4><ul style="padding-left:18px;font-size:13px;list-style:none">{src_html}</ul>'
        plain = f"{body}\n\nReferences (APA 7):\n{src_text}\n\n{AI_NOTE}\n{DISCLAIMER}"
    return plain, _wrap(title, inner, manage_url)


def send_email(to: str, subject: str, plain: str, html_body: str = "", attachments: list = None) -> str:
    """attachments: list of (filename, bytes, mime type like 'application/pdf')."""
    host = config.get("SMTP_HOST", "smtp.gmail.com")
    port = int(config.get("SMTP_PORT", "465"))
    user = config.get("SMTP_USER")
    password = config.get("SMTP_PASSWORD").replace(" ", "")
    if not user or not password:
        raise RuntimeError("Email is not configured (SMTP_USER / SMTP_PASSWORD).")
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = f"RetailMind AI <{user}>"
    msg["To"] = to
    msg.set_content(plain)
    if html_body:
        msg.add_alternative(html_body, subtype="html")
    for name, data, mime in attachments or []:
        main, sub = mime.split("/", 1)
        msg.add_attachment(data, maintype=main, subtype=sub, filename=name)
    if port == 465:
        with smtplib.SMTP_SSL(host, port, timeout=30) as server:
            server.login(user, password)
            server.send_message(msg)
    else:
        with smtplib.SMTP(host, port, timeout=30) as server:
            server.starttls()
            server.login(user, password)
            server.send_message(msg)
    return f"Email sent to {to}"


def split_message(text: str, limit: int = 3500) -> list:
    parts, current = [], ""
    for para in text.split("\n"):
        while len(para) > limit:
            if current:
                parts.append(current)
                current = ""
            parts.append(para[:limit])
            para = para[limit:]
        if len(current) + len(para) + 1 > limit:
            parts.append(current)
            current = para
        else:
            current = f"{current}\n{para}" if current else para
    if current.strip():
        parts.append(current)
    return [p.strip("\n") for p in parts if p.strip()]


# ---------------- Telegram ----------------
def _tg(method: str, **params):
    token = config.get("TELEGRAM_BOT_TOKEN")
    if not token:
        raise RuntimeError("Telegram is not configured (TELEGRAM_BOT_TOKEN missing).")
    r = requests.post(f"https://api.telegram.org/bot{token}/{method}", json=params, timeout=30)
    try:
        data = r.json()
    except ValueError:
        raise RuntimeError(f"Telegram answered with status {r.status_code}.")
    if not data.get("ok"):
        raise RuntimeError(f"Telegram: {data.get('description', 'unknown error')}")
    return data["result"]


_BOT_NAME = {}


def bot_username() -> str:
    token = config.get("TELEGRAM_BOT_TOKEN")
    if token not in _BOT_NAME:
        _BOT_NAME[token] = _tg("getMe")["username"]
    return _BOT_NAME[token]


def connect_code(email: str) -> str:
    return hashlib.sha256(email.strip().lower().encode()).hexdigest()[:12]


def connect_link(email: str) -> str:
    return f"https://t.me/{bot_username()}?start={connect_code(email)}"


def find_chat_id(email: str) -> str:
    """Finds the chat in which this person sent their personal code to the bot.
    Accepts '/start CODE' (sent by the link), the bare code, or the code inside any other text, in any letter case,
    because the Start button in Telegram Web and some desktop apps sends only '/start' without the code."""
    code = connect_code(email)
    pattern = re.compile(rf"(?<![0-9a-f]){code}(?![0-9a-f])", re.I)
    updates = _tg("getUpdates", limit=100, allowed_updates=["message"])
    for update in reversed(updates):
        message = update.get("message") or {}
        if pattern.search(message.get("text") or ""):
            return str(message["chat"]["id"])
    return ""


def start_without_code_seen() -> bool:
    """True if someone pressed Start recently without a code (typical for Telegram Web)."""
    updates = _tg("getUpdates", limit=100, allowed_updates=["message"])
    return any((u.get("message") or {}).get("text", "").strip().split("@")[0] == "/start" for u in updates[-20:])


def _to_html(text: str) -> str:
    escaped = html.escape(text, quote=False)
    return re.sub(r"\*(\S[^*\n]*?)\*", r"<b>\1</b>", escaped)


def send_telegram(chat_id: str, text: str) -> str:
    if not chat_id or not str(chat_id).lstrip("-").isdigit():
        raise TelegramNotConnected("Telegram is not connected yet. Connect it in the sidebar under Your profile.")
    parts = split_message(text)
    for part in parts:
        try:
            _tg("sendMessage", chat_id=chat_id, text=_to_html(part), parse_mode="HTML", disable_web_page_preview=True)
        except RuntimeError as exc:
            if "chat not found" in str(exc) or "blocked" in str(exc):
                raise TelegramNotConnected(
                    "Telegram could not reach this chat. Open the bot again, press Start and reconnect in the sidebar."
                )
            raise
    return f"Telegram message sent ({len(parts)} part{'s' if len(parts) > 1 else ''})"


# ---------------------------------------------------------------- Telegram documents
def send_telegram_document(chat_id: str, filename: str, data: bytes, caption: str = "") -> str:
    token = config.get("TELEGRAM_BOT_TOKEN")
    if not chat_id or not str(chat_id).lstrip("-").isdigit():
        raise TelegramNotConnected("Telegram is not connected yet.")
    r = requests.post(f"https://api.telegram.org/bot{token}/sendDocument",
                      data={"chat_id": chat_id, "caption": caption[:1000]},
                      files={"document": (filename, data, "application/pdf")}, timeout=60)
    if not r.ok or not r.json().get("ok"):
        raise RuntimeError(f"Telegram document: {r.text[:200]}")
    return "Telegram document sent"


# ---------------------------------------------------------------- Microsoft Teams (Workflows webhook)
TEAMS_HOSTS = (".logic.azure.com", ".powerplatform.com", ".powerautomate.com", ".azure-api.net")


class TeamsNotConnected(RuntimeError):
    """No Teams workflow address saved for this person yet."""


def check_teams_url(url: str) -> str:
    url = (url or "").strip()
    host = urlparse(url).hostname or ""
    if not url.startswith("https://") or not host.endswith(TEAMS_HOSTS):
        raise ValueError("This does not look like a Teams Workflows address. Copy the full URL that Teams shows after "
                         "you created the workflow 'Send webhook alerts to a channel'.")
    return url


def send_teams(webhook_url: str, card: dict) -> str:
    if not webhook_url:
        raise TeamsNotConnected("Teams is not connected yet. Click Connect Teams in the sidebar.")
    url = check_teams_url(webhook_url)
    payload = {"type": "message", "attachments": [
        {"contentType": "application/vnd.microsoft.card.adaptive", "contentUrl": None, "content": card}]}
    r = requests.post(url, json=payload, timeout=30)
    if r.status_code not in (200, 201, 202):
        raise RuntimeError(f"Teams answered with status {r.status_code}: {r.text[:200]}")
    return "Posted to Microsoft Teams"


def teams_test_card() -> dict:
    return {"type": "AdaptiveCard", "$schema": "http://adaptivecards.io/schemas/adaptive-card.json", "version": "1.4",
            "body": [{"type": "TextBlock", "text": "RETAILMIND AI", "size": "Small", "weight": "Bolder", "color": "Good"},
                     {"type": "TextBlock", "text": "This channel is connected.", "size": "Large", "weight": "Bolder", "wrap": True},
                     {"type": "TextBlock", "wrap": True, "isSubtle": True,
                      "text": "Briefings you set up for Microsoft Teams will appear here."}],
            "actions": [{"type": "Action.OpenUrl", "title": "Open RetailMind AI", "url": briefing_url()}]}


# ---------------------------------------------------------------- WhatsApp (Meta Cloud API, approved template)
class WhatsAppNotConnected(RuntimeError):
    """No WhatsApp number saved or WhatsApp not configured."""


def whatsapp_ready() -> bool:
    return config.has("WHATSAPP_TOKEN", "WHATSAPP_PHONE_NUMBER_ID")


def clean_number(number: str) -> str:
    digits = re.sub(r"\D", "", number or "")
    if digits.startswith("00"):
        digits = digits[2:]
    if digits.startswith("0"):  # national format like 0176...: assume Germany
        digits = "49" + digits[1:]
    if not 8 <= len(digits) <= 15:
        raise ValueError("Please enter the mobile number with country code, for example +49 176 12345678.")
    return digits


def _wa_param(text: str, limit: int) -> str:
    # template parameters may not contain line breaks, tabs or more than 4 spaces in a row
    text = re.sub(r"\s+", " ", text or "").strip()
    return (text[: limit - 1] + "…") if len(text) > limit else (text or "-")


def send_whatsapp(number: str, topic: str, key_message: str, delivery_id: str) -> str:
    """Sends the approved template: topic and key message in the text, a button that opens the full briefing."""
    if not whatsapp_ready():
        raise WhatsAppNotConnected("WhatsApp is not set up (WHATSAPP_TOKEN / WHATSAPP_PHONE_NUMBER_ID missing).")
    if not number:
        raise WhatsAppNotConnected("WhatsApp is not connected yet. Click Connect WhatsApp in the sidebar.")
    version = config.get("WHATSAPP_API_VERSION", "v25.0")
    url = f"https://graph.facebook.com/{version}/{config.get('WHATSAPP_PHONE_NUMBER_ID')}/messages"
    body = {
        "messaging_product": "whatsapp", "recipient_type": "individual", "to": clean_number(number), "type": "template",
        "template": {
            "name": config.get("WHATSAPP_TEMPLATE", "retailmind_briefing"),
            "language": {"code": config.get("WHATSAPP_TEMPLATE_LANG", "en")},
            "components": [
                {"type": "body", "parameters": [{"type": "text", "text": _wa_param(topic, 60)},
                                                {"type": "text", "text": _wa_param(key_message, 300)}]},
                {"type": "button", "sub_type": "url", "index": "0",
                 "parameters": [{"type": "text", "text": delivery_id or "welcome"}]},
            ],
        },
    }
    r = requests.post(url, json=body, headers={"Authorization": f"Bearer {config.get('WHATSAPP_TOKEN')}"}, timeout=30)
    try:
        data = r.json()
    except ValueError:
        raise RuntimeError(f"WhatsApp answered with status {r.status_code}.")
    if r.status_code >= 300 or "error" in data:
        err = data.get("error", {})
        raise RuntimeError(f"WhatsApp: {err.get('message', 'unknown error')} (code {err.get('code', r.status_code)})")
    return "WhatsApp message sent"
