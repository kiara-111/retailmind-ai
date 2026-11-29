"""Turns a structured briefing (headline, lead, sections, bottom line) into email HTML, plain text,
Telegram text and Markdown for the app. The model writes the content, this module owns the layout."""
import html
import math

from . import kb

# Email palette (inline styles; contrast against white checked: text 16.4:1, muted 6.0:1, accent 6.1:1)
INK, MUTED, ACCENT = "#1B1F1C", "#5F6368", "#1F6F4A"
FONT = "-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Helvetica,Arial,sans-serif"


def impl(s: dict) -> str:
    """Implication for marketing practice (older briefings stored it as "rewe")."""
    return s.get("impl") or s.get("rewe") or ""


def _cite(a_id: str) -> str:
    a = kb.by_id().get(a_id)
    return kb.intext(a) if a else ""


def _source_line(a_id: str) -> str:
    a = kb.by_id().get(a_id)
    return f"{kb.intext(a)} · {a['journal']}" if a else ""


def words(b: dict) -> int:
    parts = [b.get("headline", ""), b.get("lead", ""), b.get("takeaway", ""), b.get("caveat", "")]
    parts += [s.get(k, "") for s in b.get("sections", []) for k in ("what", "why", "impl", "rewe")]
    parts += [x.get("text", "") for x in b.get("bullets", [])]
    parts += [o.get(k, "") for o in b.get("options", []) for k in ("title", "action", "measure")]
    parts += [b.get("start_with", ""), b.get("decide_by", "")]
    return len(" ".join(parts).split())


def reading_minutes(b: dict) -> int:
    return max(1, math.ceil(words(b) / 220))


def _cites(ids: list) -> str:
    return "; ".join(c for c in (_cite(i) for i in ids) if c)


def _practice_lines(b: dict, bold=lambda t: f"**{t}**", small=lambda t: f"*{t}*") -> list:
    """Shared text for the 'Put it into practice' part (Markdown, plain text, Telegram)."""
    if not b.get("options"):
        return []
    out = [bold("Put it into practice: options to test"), ""]
    for i, o in enumerate(b["options"]):
        head = f"Option {chr(65 + i)}: {o['title']}"
        out += [bold(head), o["action"],
                small(f"Effort: {o['effort']} · Owner: {o['owner']} · Measure: {o['measure']} · "
                      f"Based on: {_cites(o['based_on'])}"), ""]
    if b.get("start_with"):
        out.append(f"{bold('Start with:')} {b['start_with']}")
    if b.get("decide_by"):
        out.append(f"{bold('How to decide:')} {b['decide_by']}")
    return out + [""]


# ---------------------------------------------------------------- Markdown (app, delivery log)
def to_markdown(b: dict) -> str:
    out = [f"## {b['headline']}", "", b["lead"], ""]
    for s in b.get("sections", []):
        out += [f"### {s['mechanism']}", "", f"**What is happening?** {s['what']}", "",
                f"**Why does it work?** {s['why']}", "", f"**For marketing practice (hypothesis):** {impl(s)}", "",
                f"*Source: {_source_line(s['id'])}*", ""]
    for x in b.get("bullets", []):
        out.append(f"- {x['text']} ({_cite(x['id'])})")
    if b.get("bullets"):
        out.append("")
    if b.get("takeaway"):
        out += [f"**Bottom line (hypothesis):** {b['takeaway']}", ""]
    out += [x for line in _practice_lines(b) if line for x in (line, "")]
    if b.get("questions"):
        out += ["**Questions for the meeting**", ""] + [f"{i}. {q}" for i, q in enumerate(b["questions"], 1)] + [""]
    if b.get("caveat"):
        out += [f"*Keep in mind: {b['caveat']}*"]
    return "\n".join(out).strip()


# ---------------------------------------------------------------- plain text email part
def to_plain(b: dict) -> str:
    out = [b["headline"].upper(), "", b["lead"], ""]
    for s in b.get("sections", []):
        out += [s["mechanism"].upper(), f"What is happening? {s['what']}", f"Why does it work? {s['why']}",
                f"For marketing practice (hypothesis): {impl(s)}", f"Source: {_source_line(s['id'])}", ""]
    for x in b.get("bullets", []):
        out.append(f"- {x['text']} ({_cite(x['id'])})")
    if b.get("takeaway"):
        out += ["", f"BOTTOM LINE (hypothesis): {b['takeaway']}", ""]
    out += _practice_lines(b, bold=lambda t: t.upper() if t.endswith("test") else t, small=lambda t: t)
    if b.get("caveat"):
        out += [f"Keep in mind: {b['caveat']}"]
    return "\n".join(out).strip()


# ---------------------------------------------------------------- Telegram
def to_telegram(b: dict) -> str:
    out = [f"*{b['headline']}*", "", b["lead"], ""]
    for s in b.get("sections", []):
        out += [f"*{s['mechanism']}*", f"{s['what']} {s['why']}", f"For marketing practice (hypothesis): {impl(s)}",
                f"Source: {_cite(s['id'])}", ""]
    for x in b.get("bullets", []):
        out.append(f"• {x['text']} ({_cite(x['id'])})")
    if b.get("takeaway"):
        out += ["", f"*Bottom line (hypothesis):* {b['takeaway']}", ""]
    out += _practice_lines(b, bold=lambda t: f"*{t}*", small=lambda t: t)
    if b.get("caveat"):
        out += [f"Keep in mind: {b['caveat']}"]
    return "\n".join(out).strip()


# ---------------------------------------------------------------- email HTML
def _p(text: str, size: int = 15, color: str = INK, extra: str = "") -> str:
    return (f'<p style="margin:0 0 12px;font-size:{size}px;line-height:1.6;color:{color};{extra}">'
            f"{html.escape(text, quote=False)}</p>")


def _label(text: str) -> str:
    return (f'<div style="font-size:11px;letter-spacing:.08em;text-transform:uppercase;color:{MUTED};'
            f'font-weight:600;margin:0 0 4px">{html.escape(text)}</div>')


def to_email_html(b: dict, topics: list, sources: list) -> str:
    """Inner HTML of the email body (the header and footer frame is added by channels._wrap)."""
    n = len(sources)
    meta = (f"{n} peer reviewed stud{'y' if n == 1 else 'ies'} · {html.escape(', '.join(topics) or 'All topics')}"
            f" · about {reading_minutes(b)} min read")
    parts = [
        f'<div style="font-size:12px;color:{MUTED};margin:0 0 14px">{meta}</div>',
        f'<h1 style="margin:0 0 14px;font-size:24px;line-height:1.3;color:{INK};font-weight:700">'
        f"{html.escape(b['headline'], quote=False)}</h1>",
        _p(b["lead"], 16, INK),
    ]
    for i, s in enumerate(b.get("sections", []), 1):
        parts.append(
            f'<div style="margin:22px 0 0;padding:18px 20px;border:1px solid #E3E7E4;border-left:4px solid {ACCENT};'
            f'border-radius:10px;background:#FFFFFF">'
            f'<div style="font-size:11px;letter-spacing:.08em;text-transform:uppercase;color:{ACCENT};font-weight:700;'
            f'margin:0 0 6px">Finding {i}</div>'
            f'<h2 style="margin:0 0 12px;font-size:18px;line-height:1.35;color:{INK}">{html.escape(s["mechanism"])}</h2>'
            f'{_label("What is happening")}{_p(s["what"], 15)}'
            f'{_label("Why it works")}{_p(s["why"], 15)}'
            f'<div style="margin:6px 0 10px;padding:10px 14px;border:1.5px dashed #C08A14;border-radius:8px;'
            f'background:#FFF8E8">{_label("For marketing practice · hypothesis")}{_p(impl(s), 15, INK, "margin:0")}</div>'
            f'<div style="font-size:12px;color:{MUTED}">Source: {html.escape(_source_line(s["id"]))}</div>'
            f"</div>"
        )
    if b.get("bullets"):
        items = "".join(
            f'<li style="margin:0 0 10px;font-size:15px;line-height:1.6;color:{INK}">{html.escape(x["text"], quote=False)}'
            f' <span style="font-size:12px;color:{MUTED}">({html.escape(_cite(x["id"]))})</span></li>'
            for x in b["bullets"])
        parts.append(f'<ul style="margin:18px 0 0;padding-left:20px">{items}</ul>')
    if b.get("takeaway"):
        parts.append(
            f'<div style="margin:24px 0 0;padding:16px 20px;border-radius:10px;background:#EEF5F0">'
            f'<div style="font-size:11px;letter-spacing:.08em;text-transform:uppercase;color:{ACCENT};font-weight:700;'
            f'margin:0 0 6px">Bottom line · hypothesis</div>{_p(b["takeaway"], 16, INK, "margin:0;font-weight:600")}</div>')
    parts.append(_practice_html(b))
    if b.get("caveat"):
        parts.append(_p(f"Keep in mind: {b['caveat']}", 13, MUTED, "margin:16px 0 0;font-style:italic"))
    refs = "".join(f'<div style="margin:0 0 6px">{s["apa_html"]}</div>' for s in sources)
    parts.append(
        f'<div style="margin:28px 0 0;padding:14px 0 0;border-top:1px solid #E3E7E4;font-size:11px;line-height:1.5;'
        f'color:{MUTED}"><div style="font-weight:600;margin:0 0 6px">References (APA 7)</div>{refs}</div>')
    return f'<div style="font-family:{FONT}">' + "".join(parts) + "</div>"


# ---------------------------------------------------------------- "Put it into practice" (email)
EFFORT_STYLE = {"low": ("#1F6F4A", "#EEF5F0", "Low effort"), "medium": ("#8A5A00", "#FFF4DC", "Medium effort"),
                "high": ("#9B2C2C", "#FDECEC", "High effort")}


def _chip(text: str, fg: str = MUTED, bg: str = "#F3F5F2") -> str:
    return (f'<span style="display:inline-block;margin:0 6px 6px 0;padding:3px 9px;border-radius:999px;background:{bg};'
            f'color:{fg};font-size:12px;line-height:1.4;font-weight:600">{html.escape(text)}</span>')


def _practice_html(b: dict) -> str:
    if not b.get("options"):
        return ""
    cards = []
    for i, o in enumerate(b["options"]):
        fg, bg, label = EFFORT_STYLE.get(o["effort"], EFFORT_STYLE["medium"])
        cards.append(
            f'<div style="margin:12px 0 0;padding:16px 18px;border:1px solid #E3E7E4;border-radius:10px;background:#FFFFFF">'
            f'<div style="font-size:11px;letter-spacing:.08em;text-transform:uppercase;color:{MUTED};font-weight:700;'
            f'margin:0 0 4px">Option {chr(65 + i)}</div>'
            f'<div style="font-size:16px;font-weight:700;color:{INK};margin:0 0 8px">{html.escape(o["title"])}</div>'
            f'{_p(o["action"], 15)}'
            f'<div>{_chip(label, fg, bg)}{_chip("Owner: " + o["owner"])}{_chip("Measure: " + o["measure"])}</div>'
            f'<div style="font-size:12px;color:{MUTED};margin:2px 0 0">Based on: {html.escape(_cites(o["based_on"]))}</div>'
            f"</div>")
    decide = ""
    if b.get("start_with") or b.get("decide_by"):
        rows = ""
        if b.get("start_with"):
            rows += f'{_label("Start with")}{_p(b["start_with"], 15)}'
        if b.get("decide_by"):
            rows += f'{_label("How to decide")}{_p(b["decide_by"], 15, INK, "margin:0")}'
        decide = (f'<div style="margin:14px 0 0;padding:14px 18px;border-radius:10px;background:#F3F5F2">{rows}</div>')
    return (f'<div style="margin:30px 0 0">'
            f'<div style="font-size:11px;letter-spacing:.08em;text-transform:uppercase;color:{ACCENT};font-weight:700;'
            f'margin:0 0 4px">Put it into practice</div>'
            f'<h2 style="margin:0 0 4px;font-size:20px;line-height:1.3;color:{INK}">Options to test</h2>'
            f'<div style="font-size:13px;color:{MUTED};margin:0 0 4px">Ideas derived from the studies above. '
            f"Each one is a hypothesis to pilot, not a proven result.</div>"
            + "".join(cards) + decide + "</div>")


# ---------------------------------------------------------------- share text and Teams card
def share_text(b: dict) -> str:
    """Two sentences for chats and forwarding: key message plus the bottom line."""
    parts = [b.get("headline", "")]
    if b.get("takeaway"):
        parts.append(b["takeaway"])
    return " ".join(p for p in parts if p).strip()


def _tb(text: str, **kw) -> dict:
    return {"type": "TextBlock", "text": text, "wrap": True, **kw}


def to_adaptive_card(b: dict, title: str, topics: list, sources: list, link: str) -> dict:
    """Adaptive Card 1.4 for Microsoft Teams. Long texts are kept short; the full version is one click away."""
    body = [
        _tb(f"RETAILMIND AI · {title.upper()}", size="Small", weight="Bolder", color="Good", spacing="None"),
        _tb(b["headline"], size="Large", weight="Bolder", spacing="Small"),
        _tb(b["lead"], spacing="Small"),
    ]
    for i, s in enumerate(b.get("sections", []), 1):
        body.append({"type": "Container", "separator": True, "spacing": "Medium", "items": [
            _tb(f"FINDING {i} · {s['mechanism'].upper()}", weight="Bolder", size="Small", color="Accent"),
            _tb(s["what"], spacing="Small"),
            _tb(f"For marketing practice (hypothesis): {impl(s)}", spacing="Small", color="Warning"),
            _tb(f"Source: {_source_line(s['id'])}", size="Small", isSubtle=True, spacing="Small"),
        ]})
    for x in b.get("bullets", []):
        body.append(_tb(f"- {x['text']} ({_cite(x['id'])})", spacing="Small"))
    if b.get("takeaway"):
        body.append({"type": "Container", "style": "good", "spacing": "Medium", "items": [
            _tb("BOTTOM LINE · HYPOTHESIS", size="Small", weight="Bolder"), _tb(b["takeaway"], weight="Bolder")]})
    if b.get("options"):
        facts = [{"title": f"Option {chr(65 + i)}", "value": f"{o['title']} · {o['effort']} effort · KPI: {o['measure']}"}
                 for i, o in enumerate(b["options"])]
        body += [_tb("OPTIONS TO TEST", size="Small", weight="Bolder", spacing="Medium"), {"type": "FactSet", "facts": facts}]
        if b.get("start_with"):
            body.append(_tb(f"**Start with:** {b['start_with']}", spacing="Small"))
        if b.get("decide_by"):
            body.append(_tb(f"**How to decide:** {b['decide_by']}", spacing="Small"))
    if b.get("questions"):
        body.append(_tb("QUESTIONS FOR THE MEETING", size="Small", weight="Bolder", spacing="Medium"))
        body += [_tb(f"{i}. {q}", spacing="None") for i, q in enumerate(b["questions"], 1)]
    refs = "  \n".join(s["apa"] for s in sources)
    body += [_tb("References (APA 7)", size="Small", weight="Bolder", isSubtle=True, spacing="Medium", separator=True),
             _tb(refs, size="Small", isSubtle=True, spacing="None"),
             _tb("Written by AI (Claude) from the listed peer reviewed studies. Student prototype, CBS International Business School.",
                 size="Small", isSubtle=True)]
    return {"type": "AdaptiveCard", "$schema": "http://adaptivecards.io/schemas/adaptive-card.json", "version": "1.4",
            "msteams": {"width": "Full"}, "body": body,
            "actions": [{"type": "Action.OpenUrl", "title": "Read the full briefing", "url": link}]}
