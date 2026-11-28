"""Workflow view: shows the backend as a node graph (in the style of n8n) with live numbers and a replay
of real runs. Nothing here runs the pipeline; it only describes and visualises what core/engine.py does."""
import json
from datetime import timedelta

from . import kb, llm, schedule

# ------------------------------------------------------------------ icons (simple line icons, 24x24)
ICONS = {
    "clock": '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
    "hand": '<path d="M8 13V5.5a1.5 1.5 0 0 1 3 0V12"/><path d="M11 11.5v-2a1.5 1.5 0 0 1 3 0V12"/><path d="M14 10.5a1.5 1.5 0 0 1 3 0V12"/><path d="M17 11.5a1.5 1.5 0 0 1 3 0V15a6 6 0 0 1-6 6h-1.5a6 6 0 0 1-4.6-2.2L5 15.5a1.6 1.6 0 0 1 2.4-2.1L8 14"/>',
    "branch": '<circle cx="6" cy="5" r="2"/><circle cx="6" cy="19" r="2"/><circle cx="18" cy="8" r="2"/><path d="M6 7v10"/><path d="M18 10c0 4-6 3-11 7"/>',
    "db": '<ellipse cx="12" cy="5" rx="8" ry="3"/><path d="M4 5v6c0 1.7 3.6 3 8 3s8-1.3 8-3V5"/><path d="M4 11v6c0 1.7 3.6 3 8 3s8-1.3 8-3v-6"/>',
    "book": '<path d="M4 5a2 2 0 0 1 2-2h13v16H6a2 2 0 0 0-2 2z"/><path d="M4 21V5"/><path d="M9 8h6"/>',
    "spark": '<path d="M12 3l1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8z"/><path d="M19 15l.8 2.2L22 18l-2.2.8L19 21l-.8-2.2L16 18l2.2-.8z"/>',
    "shield": '<path d="M12 3l8 3v6c0 4.5-3.4 8.2-8 9-4.6-.8-8-4.5-8-9V6z"/><path d="M8.5 12l2.5 2.5 4.5-5"/>',
    "layout": '<rect x="3" y="3" width="18" height="18" rx="2"/><path d="M3 9h18"/><path d="M9 9v12"/>',
    "switch": '<path d="M4 12h6"/><path d="M10 12l4-6h6"/><path d="M10 12l4 6h6"/><path d="M17 3l3 3-3 3"/><path d="M17 15l3 3-3 3"/>',
    "mail": '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="M3 7l9 6 9-6"/>',
    "send": '<path d="M21 3L3 10.5l7 2.5 2.5 7z"/><path d="M21 3l-11 10"/>',
    "list": '<path d="M8 6h13"/><path d="M8 12h13"/><path d="M8 18h13"/><circle cx="4" cy="6" r="1"/><circle cx="4" cy="12" r="1"/><circle cx="4" cy="18" r="1"/>',
    "chart": '<path d="M4 20V10"/><path d="M10 20V4"/><path d="M16 20v-7"/><path d="M22 20H2"/>',
    "chat": '<path d="M21 12a8 8 0 0 1-11.6 7.1L4 20l1-4.6A8 8 0 1 1 21 12z"/>',
    "star": '<path d="M12 3l2.7 5.6 6.1.9-4.4 4.3 1 6.1L12 17l-5.4 2.9 1-6.1L3.2 9.5l6.1-.9z"/>',
    "brain": '<path d="M9 4a3 3 0 0 0-3 3 3 3 0 0 0-2 5 3 3 0 0 0 2 5 3 3 0 0 0 3 3h0a2 2 0 0 0 2-2V6a2 2 0 0 0-2-2z"/><path d="M15 4a3 3 0 0 1 3 3 3 3 0 0 1 2 5 3 3 0 0 1-2 5 3 3 0 0 1-3 3h0a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2z"/>',
    "scale": '<path d="M12 3v18"/><path d="M7 21h10"/><path d="M5 7h14"/><path d="M5 7l-3 7h6z"/><path d="M19 7l-3 7h6z"/>',
    "card": '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M7 9h10"/><path d="M7 13h6"/>',
    "teams": '<circle cx="9" cy="7" r="3"/><circle cx="17" cy="8" r="2"/><path d="M3 20v-2a5 5 0 0 1 10 0v2"/><path d="M14 20v-1.5a3.5 3.5 0 0 1 7 0V20"/>',
    "phone": '<rect x="7" y="2" width="10" height="20" rx="2"/><path d="M11 18h2"/>',
}

# kind sets the colour: trigger (orange), ai (violet), data (green), logic (grey), output (blue)
WORKFLOWS = {
    "briefing": {
        "title": "Scheduled briefing",
        "lead": "How an automation turns into an email or Telegram message, from the timer to the analytics.",
        "nodes": [
            {"id": "cron", "x": 0, "y": 0, "kind": "trigger", "icon": "clock", "title": "Every 10 minutes",
             "sub": "cron-job.org", "tool": "cron-job.org",
             "what": "An external timer calls GitHub every 10 minutes and starts the scheduler.",
             "code": "cron-job.org → GitHub workflow_dispatch API"},
            {"id": "manual", "x": 2, "y": 1.3, "kind": "trigger", "icon": "hand", "title": "Send now",
             "sub": "Button in the app", "tool": "Streamlit",
             "what": "The Send now button runs the same pipeline immediately, without waiting for the schedule.",
             "code": "app.py → engine.run(trigger='manual')"},
            {"id": "actions", "x": 1, "y": 0, "kind": "logic", "icon": "branch", "title": "Run scheduler",
             "sub": "GitHub Actions", "tool": "GitHub Actions",
             "what": "A short Python job starts on GitHub's servers and checks which automations are due.",
             "code": "scheduler.py"},
            {"id": "due", "x": 2, "y": 0, "kind": "data", "icon": "db", "title": "Find due automations",
             "sub": "Supabase", "tool": "Supabase (Postgres)",
             "what": "Reads every automation whose next send time has passed: topic, format, channel and reader.",
             "code": "store.due_subscriptions()"},
            {"id": "kb", "x": 3, "y": 0, "kind": "data", "icon": "book", "title": "Pick studies",
             "sub": "Knowledge base", "tool": "Excel knowledge base",
             "what": "Filters the peer reviewed articles by the chosen topics and rotates to studies the reader has not seen yet.",
             "code": "engine.pick_focus()"},
            {"id": "claude", "x": 4, "y": 0, "kind": "ai", "icon": "spark", "title": "Write briefing",
             "sub": "Claude", "tool": "Anthropic API",
             "what": "Claude writes the briefing as structured parts (headline, study cards, options to test). It may only cite the selected studies.",
             "code": "llm.generate_brief()"},
            {"id": "check", "x": 5, "y": 0, "kind": "logic", "icon": "shield", "title": "Evidence check",
             "sub": "Code, not AI", "tool": "Python",
             "what": "Every citation is checked against the dataset. Unknown sources and options without a source are removed.",
             "code": "kb.apply_citations()"},
            {"id": "layout", "x": 6, "y": 0, "kind": "logic", "icon": "layout", "title": "Build layout",
             "sub": "Email and message", "tool": "Python",
             "what": "Turns the parts into a designed email, a Telegram message and the app view, with APA 7 references.",
             "code": "core/brief.py"},
            {"id": "switch", "x": 7, "y": 0, "kind": "logic", "icon": "switch", "title": "Route by channel",
             "sub": "Switch", "tool": "Python",
             "what": "Sends the briefing to the channel the reader chose. If Telegram is not connected, it falls back to email.",
             "code": "engine.deliver()"},
            {"id": "email", "x": 8, "y": -1.5, "kind": "output", "icon": "mail", "title": "Email",
             "sub": "Gmail SMTP", "tool": "Gmail (SMTP)",
             "what": "Sends the HTML email with share buttons; the meeting one-pager goes along as a PDF.",
             "code": "channels.send_email()"},
            {"id": "telegram", "x": 8, "y": -0.5, "kind": "output", "icon": "send", "title": "Telegram",
             "sub": "Bot API", "tool": "Telegram Bot API", "what": "Sends the message to the reader's connected Telegram chat.",
             "code": "channels.send_telegram()"},
            {"id": "teams", "x": 8, "y": 0.5, "kind": "output", "icon": "teams", "title": "Microsoft Teams",
             "sub": "Workflows webhook", "tool": "Microsoft Teams Workflows",
             "what": "Posts the briefing as an Adaptive Card into the channel the reader connected.",
             "code": "channels.send_teams()"},
            {"id": "whatsapp", "x": 8, "y": 1.5, "kind": "output", "icon": "phone", "title": "WhatsApp",
             "sub": "Meta Cloud API", "tool": "WhatsApp Cloud API",
             "what": "Sends the approved template with topic and key message, plus a button to the full briefing.",
             "code": "channels.send_whatsapp()"},
            {"id": "log", "x": 9, "y": 0, "kind": "data", "icon": "list", "title": "Log delivery",
             "sub": "Supabase", "tool": "Supabase (Postgres)",
             "what": "Stores the result, sets the next send time and keeps the text for the Delivery log.",
             "code": "store.log_delivery()"},
            {"id": "analytics", "x": 10, "y": 0, "kind": "data", "icon": "chart", "title": "Analytics",
             "sub": "Ratings", "tool": "Supabase + Streamlit",
             "what": "Readers rate briefings. Good examples and repeated feedback are fed back into the next prompts.",
             "code": "core/feedback.py"},
        ],
        "edges": [["cron", "actions"], ["actions", "due"], ["due", "kb"], ["manual", "kb"], ["kb", "claude", "studies"],
                  ["claude", "check"], ["check", "layout", "citations"], ["layout", "switch"],
                  ["switch", "email"], ["switch", "telegram"], ["switch", "teams"], ["switch", "whatsapp"],
                  ["email", "log"], ["telegram", "log"], ["teams", "log"], ["whatsapp", "log"],
                  ["log", "analytics"]],
    },
    "ask": {
        "title": "Ask the research",
        "lead": "How a question becomes a sourced answer, and how ratings improve the next answers.",
        "nodes": [
            {"id": "q", "x": 0, "y": 0, "kind": "trigger", "icon": "chat", "title": "Question", "sub": "Chat in the app",
             "tool": "Streamlit", "what": "A reader asks a question, optionally limited to topics.", "code": "app.page_chat()"},
            {"id": "kb", "x": 1, "y": 0, "kind": "data", "icon": "book", "title": "Load studies", "sub": "Knowledge base",
             "tool": "Excel knowledge base", "what": "Loads the summaries of the articles in scope (all topics or the selected ones).",
             "code": "kb.by_topics()"},
            {"id": "guide", "x": 2, "y": -1, "kind": "data", "icon": "brain", "title": "Learned guidance",
             "sub": "From ratings", "tool": "Python",
             "what": "Highly rated answers become examples, repeated criticism becomes style rules. No retraining of the model.",
             "code": "feedback.learned_guidance()"},
            {"id": "claude", "x": 3, "y": 0, "kind": "ai", "icon": "spark", "title": "Answer", "sub": "Claude",
             "tool": "Anthropic API", "what": "Claude answers only from the loaded studies and marks REWE ideas as hypotheses.",
             "code": "llm.answer_with_citations()"},
            {"id": "check", "x": 4, "y": 0, "kind": "logic", "icon": "shield", "title": "Evidence check",
             "sub": "Code, not AI", "tool": "Python",
             "what": "Turns ids like [R05] into APA 7 citations and removes any source that is not in the dataset.",
             "code": "kb.apply_citations()"},
            {"id": "answer", "x": 5, "y": 0, "kind": "output", "icon": "card", "title": "Answer with sources",
             "sub": "APA 7 + DOI", "tool": "Streamlit", "what": "Shows the answer, the reference list and the pipeline panel.",
             "code": "app.render_answer()"},
            {"id": "judge", "x": 6, "y": 1, "kind": "ai", "icon": "scale", "title": "Groundedness check",
             "sub": "Claude as judge", "tool": "Anthropic API",
             "what": "A second Claude call scores from 1 to 5 how well the answer is backed by the cited studies.",
             "code": "feedback.auto_evaluate()"},
            {"id": "rating", "x": 6, "y": -1, "kind": "trigger", "icon": "star", "title": "Reader rating",
             "sub": "Stars and tags", "tool": "Streamlit", "what": "The reader rates the answer and can tag problems.",
             "code": "app.rating_widget()"},
            {"id": "store", "x": 7, "y": 0, "kind": "data", "icon": "db", "title": "Store interaction",
             "sub": "Supabase", "tool": "Supabase (Postgres)",
             "what": "Saves question, answer, sources, scores and ratings for Analytics and the learning loop.",
             "code": "store.log_interaction()"},
        ],
        "edges": [["q", "kb"], ["kb", "claude", "studies"], ["guide", "claude"], ["claude", "check"],
                  ["check", "answer", "citations"], ["answer", "judge"], ["answer", "rating"], ["judge", "store"],
                  ["rating", "store"], ["store", "guide", "", "loop"]],
    },
    "claim": {
        "title": "Claim check",
        "lead": "How an assumption is tested against the evidence: supported, contradicted, mixed or no evidence.",
        "nodes": [
            {"id": "c", "x": 0, "y": 0, "kind": "trigger", "icon": "chat", "title": "Claim", "sub": "Typed by the reader",
             "tool": "Streamlit", "what": "A reader enters an assumption, for example a common belief in the team.",
             "code": "app.page_claim()"},
            {"id": "kb", "x": 1, "y": 0, "kind": "data", "icon": "book", "title": "All studies", "sub": "Knowledge base",
             "tool": "Excel knowledge base", "what": "The whole dataset is checked, not only one topic.", "code": "kb.articles()"},
            {"id": "claude", "x": 2, "y": 0, "kind": "ai", "icon": "scale", "title": "Weigh evidence", "sub": "Claude",
             "tool": "Anthropic API", "what": "Claude returns a verdict with evidence and counter evidence as structured data.",
             "code": "llm.check_claim()"},
            {"id": "check", "x": 3, "y": 0, "kind": "logic", "icon": "shield", "title": "Validate sources",
             "sub": "Code, not AI", "tool": "Python",
             "what": "Evidence with an unknown source is dropped. A verdict without any valid source becomes no evidence.",
             "code": "llm.check_claim()"},
            {"id": "verdict", "x": 4, "y": 0, "kind": "output", "icon": "card", "title": "Verdict card",
             "sub": "In the app", "tool": "Streamlit", "what": "Shows the verdict, both sides of the evidence and a hypothesis for REWE.",
             "code": "app.page_claim()"},
            {"id": "store", "x": 5, "y": 0, "kind": "data", "icon": "db", "title": "Store check", "sub": "Supabase",
             "tool": "Supabase (Postgres)", "what": "Saves the check for Analytics and ratings.", "code": "store.log_interaction()"},
        ],
        "edges": [["c", "kb"], ["kb", "claude", "studies"], ["claude", "check"], ["check", "verdict"], ["verdict", "store"]],
    },
}


# ------------------------------------------------------------------ data
def _local(ts) -> str:
    try:
        return schedule.parse(ts).astimezone(schedule.TZ).strftime("%d.%m. %H:%M")
    except Exception:
        return ""


def _n(count: int, word: str) -> str:
    return f"{count} {word}{'' if count == 1 else 's'}"


def live_stats(interactions: list, deliveries: list, subs: list) -> dict:
    """Short live labels per node id, per workflow."""
    arts = kb.articles()
    now = schedule.now_utc()
    week = [d for d in deliveries if _parse(d.get("created_at")) and _parse(d["created_at"]) > now - timedelta(days=7)]
    sched = [d for d in deliveries if d.get("trigger") == "schedule"]
    sent = [d for d in deliveries if d.get("status") == "sent"]
    rated = [r for r in interactions if r.get("rating")]
    avg = sum(r["rating"] for r in rated) / len(rated) if rated else None
    by_channel = {c: sum(1 for s in subs if s.get("channel") == c) for c in ("email", "telegram", "teams", "whatsapp")}
    kb_label = f"{len(arts)} studies · {len(kb.topics())} topics"
    rating_label = f"{_n(len(rated), 'rating')} · ⌀ {avg:.1f}" if avg else "no ratings yet"
    common = {"kb": kb_label, "claude": llm.model_name()}
    return {
        "briefing": {**common,
                     "cron": f"last run {_local(sched[0]['created_at'])}" if sched else "no scheduled run yet",
                     "due": _n(len(subs), "automation"),
                     "email": _n(by_channel["email"], "automation"), "telegram": _n(by_channel["telegram"], "automation"),
                     "teams": _n(by_channel["teams"], "automation"), "whatsapp": _n(by_channel["whatsapp"], "automation"),
                     "log": f"{len(week)} in 7 days" + (f" · {round(100 * len(sent) / len(deliveries))}% ok" if deliveries else ""),
                     "analytics": rating_label},
        "ask": {**common, "store": _n(sum(1 for r in interactions if r.get("kind") == "chat"), "answer") + " stored",
                "rating": rating_label, "guide": "active" if len(rated) >= 2 else "needs ratings"},
        "claim": {**common, "store": _n(sum(1 for r in interactions if r.get("kind") == "claim"), "check") + " stored"},
    }


def _parse(ts):
    try:
        return schedule.parse(ts)
    except Exception:
        return None


def runs(workflow: str, interactions: list, deliveries: list) -> list:
    kind = {"briefing": "delivery", "ask": "chat", "claim": "claim"}[workflow]
    out = []
    for r in interactions:
        if r.get("kind") != kind:
            continue
        status = trigger = None
        if kind == "delivery":
            t = _parse(r.get("created_at"))
            for d in deliveries:
                dt = _parse(d.get("created_at"))
                if t and dt and abs((dt - t).total_seconds()) < 180 and d.get("channel") == r.get("channel"):
                    status, trigger = d.get("status"), d.get("trigger")
                    break
        out.append({**r, "status": status, "trigger": trigger})
    return out[:25]


def run_label(r: dict) -> str:
    text = (r.get("question") or "").strip().replace("\n", " ")
    return f"{_local(r.get('created_at'))} · {text[:70]}"


def run_values(workflow: str, r: dict) -> dict:
    """Per node: what this particular run did (shown in the detail panel), plus which nodes it passed."""
    lookup = kb.by_id()
    ids = r.get("cited_ids") or []
    cites = [kb.intext(lookup[i]) for i in ids if i in lookup]
    topics = ", ".join(r.get("topics") or []) or "All topics"
    v, skip, counts = {}, [], {}
    claude = {"Model": r.get("model") or llm.model_name()}
    if r.get("latency_ms"):
        claude["Time"] = f"{r['latency_ms'] / 1000:.1f} s"
    check = {"Citations kept": str(r.get("n_citations") if r.get("n_citations") is not None else len(ids))}
    if r.get("auto_score"):
        check["Groundedness"] = f"{r['auto_score']} / 5"
    counts["studies"] = f"{len(ids)} stud{'y' if len(ids) == 1 else 'ies'}"
    counts["citations"] = f"{len(ids)} verified"
    if workflow == "briefing":
        manual = r.get("trigger") == "manual"
        skip += ["cron", "actions", "due"] if manual else ["manual"]
        channel = r.get("channel") or "email"
        skip += [c for c in ("email", "telegram", "teams", "whatsapp") if c != channel]
        v["manual" if manual else "cron"] = {"Started": _local(r.get("created_at")), "Trigger": "Send now" if manual else "Schedule"}
        v["kb"] = {"Topics": topics, "Studies": "; ".join(cites) or "none"}
        v["claude"] = {**claude, "Format": llm.FORMATS.get(r.get("format"), r.get("format") or "")}
        v["check"] = check
        v["layout"] = {"Title": r.get("question") or "", "Length": f"{r.get('answer_words') or '?'} words"}
        v["switch"] = {"Channel": llm.CHANNELS.get(channel, channel)}
        v[channel] = {"Status": r.get("status") or "sent"}
        v["log"] = {"Status": r.get("status") or "sent"}
        v["analytics"] = {"Reader rating": f"{r['rating']} / 5" if r.get("rating") else "not rated yet"}
    elif workflow == "ask":
        v["q"] = {"Question": r.get("question") or "", "Asked": _local(r.get("created_at"))}
        v["kb"] = {"Topics": topics}
        v["claude"] = claude
        v["check"] = check
        v["answer"] = {"Sources": "; ".join(cites) or "none", "Length": f"{r.get('answer_words') or '?'} words"}
        v["judge"] = {"Score": f"{r['auto_score']} / 5" if r.get("auto_score") else "not run"}
        v["rating"] = {"Rating": f"{r['rating']} / 5" if r.get("rating") else "not rated yet",
                       "Tags": ", ".join(r.get("tags") or []) or "none"}
        v["store"] = {"Saved": _local(r.get("created_at")) or "yes"}
        if not r.get("auto_score"):
            skip.append("judge")
        if not r.get("rating"):
            skip.append("rating")
    else:
        v["c"] = {"Claim": r.get("question") or "", "Checked": _local(r.get("created_at"))}
        v["kb"] = {"Scope": f"{len(kb.articles())} studies"}
        v["claude"] = claude
        v["check"] = check
        v["verdict"] = {"Sources": "; ".join(cites) or "none"}
        v["store"] = {"Saved": _local(r.get("created_at")) or "yes"}
    return {"values": v, "skip": skip, "counts": counts}


EXAMPLE = {"briefing": {"created_at": None, "trigger": "schedule", "channel": "email", "format": "report",
                        "topics": ["Pricing & Promotions"], "cited_ids": [], "question": "Research report: Pricing & Promotions"},
           "ask": {"question": "Do loyalty points change how often people shop?", "topics": []},
           "claim": {"question": "Shoppers notice when pack sizes shrink."}}


# ------------------------------------------------------------------ HTML
def build_html(workflow: str, live: dict, run: dict, dark: bool, run_title: str) -> str:
    wf = WORKFLOWS[workflow]
    data = {"nodes": wf["nodes"], "edges": wf["edges"], "live": live.get(workflow, {}), "run": run,
            "icons": ICONS, "dark": dark, "runTitle": run_title}
    return TEMPLATE.replace("__DATA__", json.dumps(data, ensure_ascii=False).replace("</", "<\\/"))


TEMPLATE = r"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
@font-face{font-family:"RM Display";src:url(/app/static/fonts/chakra-petch-latin-600-normal.woff2) format("woff2");font-weight:600}
@font-face{font-family:"RM Mono";src:url(/app/static/fonts/ibm-plex-mono-latin-400-normal.woff2) format("woff2");font-weight:400}
@font-face{font-family:"RM Mono";src:url(/app/static/fonts/ibm-plex-mono-latin-600-normal.woff2) format("woff2");font-weight:600}
:root{--bg:#EFEBE2;--dot:#D3CCBB;--card:#FBF9F4;--ink:#0C1A14;--muted:#55605A;--line:#B4AD9C;--border:#CFC8B8;
--ok:#1F7A4D;--trigger:#C07A10;--ai:#6A4FC4;--data:#1F6F4A;--logic:#5F6368;--output:#2F64B8;--panel:#F4F1EA;--chip:#E6E0D2}
.dark{--bg:#0C1A14;--dot:#203A2D;--card:#14271E;--ink:#F1EEE6;--muted:#A9B3AC;--line:#3E5A4B;--border:#2C4136;
--ok:#5BC08C;--trigger:#E0A526;--ai:#A08BEA;--data:#5BC08C;--logic:#A3ABA6;--output:#6E9FEA;--panel:#0F2219;--chip:#1C3328}
*{box-sizing:border-box}html,body{margin:0;height:100%;font-family:"RM Mono",ui-monospace,Menlo,monospace;color:var(--ink);background:transparent}
.node .tt,#panel h3,#bar .t,button{font-family:"RM Display",sans-serif!important;text-transform:uppercase;letter-spacing:.04em}
.node .st,.node .lv{font-family:"RM Mono",monospace}
#wrap{border:1px solid var(--border);overflow:hidden;background:var(--bg)}
#bar{display:flex;align-items:center;gap:8px;padding:9px 12px;border-bottom:1px solid var(--border);background:var(--panel);font-size:13px}
#bar .t{font-weight:600;flex:1;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
button{font:inherit;font-size:13px;border:1px solid var(--border);background:var(--card);color:var(--ink);border-radius:0;padding:5px 10px;cursor:pointer}
button.primary{background:var(--trigger);border-color:var(--trigger);color:#0C1A14;font-weight:600;clip-path:polygon(0 0,calc(100% - 8px) 0,100% 8px,100% 100%,0 100%)}
button:focus-visible{outline:2px solid var(--output);outline-offset:2px}
#canvas{position:relative;height:400px;overflow:hidden;cursor:grab;
background-image:radial-gradient(var(--dot) 1.1px,transparent 1.1px);background-size:18px 18px}
#stage{position:absolute;left:0;top:0;transform-origin:0 0}
svg.edges{position:absolute;left:0;top:0;overflow:visible;pointer-events:none}
.edge{fill:none;stroke:var(--line);stroke-width:2}
.edge.loop{stroke-dasharray:6 5}
.edge.on{stroke:var(--ok)}
.edge.off{opacity:.25}
.elabel{font-size:11px;fill:var(--muted)}
.elabel.on{fill:var(--ok);font-weight:600}
.dotmove{fill:var(--ok)}
.node{position:absolute;width:132px;text-align:center;cursor:pointer;user-select:none}
.box{width:76px;height:76px;margin:0 auto;border-radius:4px;background:var(--card);border:2px solid var(--border);
display:flex;align-items:center;justify-content:center;position:relative;transition:border-color .2s,box-shadow .2s,opacity .2s;
box-shadow:0 1px 2px rgba(0,0,0,.06)}
.node.trigger .box{border-radius:38px 4px 4px 38px}
.box svg{width:34px;height:34px;fill:none;stroke-width:1.7;stroke-linecap:round;stroke-linejoin:round}
.trigger svg{stroke:var(--trigger)}.ai svg{stroke:var(--ai)}.data svg{stroke:var(--data)}.logic svg{stroke:var(--logic)}.output svg{stroke:var(--output)}
.node .tt{font-size:13px;font-weight:600;margin-top:7px;line-height:1.25}
.node .st{font-size:11.5px;color:var(--muted);line-height:1.3}
.node .lv{display:inline-block;margin-top:4px;font-size:10.5px;color:var(--muted);background:var(--chip);border-radius:999px;padding:1px 7px;max-width:132px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.node.sel .box{border-color:var(--output);box-shadow:0 0 0 4px rgba(47,111,214,.18)}
.node.active .box{border-color:var(--trigger);box-shadow:0 0 0 5px rgba(224,165,38,.22)}
.node.done .box{border-color:var(--ok)}
.node.off{opacity:.35}
.node.failed .box{border-color:#C8312F;box-shadow:0 0 0 5px rgba(200,49,47,.15)}
.node.failed .badge{display:flex;background:#C8312F}
.compact #canvas{height:175px}.compact .node{width:112px}.compact .node .lv{max-width:112px}.compact #panel,.compact #legend,.compact #bar,.compact #zoom{display:none}
#strip{display:none;align-items:center;gap:8px;padding:9px 14px;border-top:1px solid var(--border);background:var(--panel);font-size:13px;min-height:40px}
.compact #strip{display:flex}
#msg{flex:1;min-width:0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}#strip .dot{width:9px;height:9px;border-radius:50%;background:var(--muted);flex:none}
#strip.running .dot{background:var(--trigger);animation:bl 1s ease-in-out infinite}#strip.sent .dot{background:var(--ok)}
#strip.failed .dot{background:#C8312F}#strip.waiting .dot{background:var(--trigger)}
@keyframes bl{50%{opacity:.25}}#strip .tm{color:var(--muted);margin-left:auto;font-variant-numeric:tabular-nums}
.badge{position:absolute;right:-8px;top:-8px;width:22px;height:22px;border-radius:50%;background:var(--ok);color:#fff;display:none;align-items:center;justify-content:center;font-size:13px;font-weight:700}
.node.done .badge{display:flex}
.spin{position:absolute;inset:-6px;border-radius:inherit;border:2px solid transparent;border-top-color:var(--trigger);animation:sp .8s linear infinite;display:none}
.node.active .spin{display:block}@keyframes sp{to{transform:rotate(360deg)}}
#legend{position:absolute;left:12px;bottom:10px;display:flex;gap:12px;font-size:11px;color:var(--muted);background:var(--panel);padding:5px 10px;border-radius:8px;border:1px solid var(--border)}
#legend i{display:inline-block;width:9px;height:9px;border-radius:3px;margin-right:4px;vertical-align:-1px}
#zoom{position:absolute;right:12px;bottom:10px;display:flex;gap:4px}
#zoom button{width:32px;padding:5px 0}
#panel{border-top:1px solid var(--border);background:var(--panel);padding:14px 16px;min-height:150px;font-size:13.5px;line-height:1.5}
#panel h3{margin:0 0 2px;font-size:16px}
#panel .k{font-size:11px;letter-spacing:.07em;text-transform:uppercase;color:var(--muted);font-weight:600;margin:10px 0 3px}
#panel .cols{display:grid;grid-template-columns:1.3fr 1fr;gap:18px}
#panel table{border-collapse:collapse;width:100%}#panel td{padding:3px 0;vertical-align:top;border-bottom:1px solid var(--border)}
#panel td:first-child{color:var(--muted);width:38%;padding-right:10px}
code{font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:12px;background:var(--chip);padding:1px 6px;border-radius:5px}
.hint{color:var(--muted)}
@media (max-width:640px){#panel .cols{grid-template-columns:1fr}}
@media (prefers-reduced-motion:reduce){.spin{animation:none}}
</style></head><body><div id="wrap">
<div id="bar"><span class="t" id="rt"></span><button id="play" class="primary">▶ Replay this run</button><button id="reset">Reset</button></div>
<div id="canvas"><div id="stage"><svg class="edges" id="edges"></svg></div>
<div id="legend"><span><i style="background:var(--trigger)"></i>Trigger</span><span><i style="background:var(--ai)"></i>AI step</span><span><i style="background:var(--data)"></i>Data</span><span><i style="background:var(--logic)"></i>Logic</span><span><i style="background:var(--output)"></i>Output</span></div>
<div id="zoom"><button id="zin" aria-label="Zoom in">+</button><button id="zout" aria-label="Zoom out">−</button><button id="zfit" aria-label="Fit to view">⤢</button></div></div>
<div id="strip"><span class="dot"></span><span id="msg"></span><span class="tm" id="tm"></span></div>
<div id="panel"><span class="hint">Click a step to see what it does, which tool runs it and what happened in the selected run.</span></div>
</div><script>
const D = __DATA__;
if (D.dark) document.documentElement.classList.add("dark");
if (D.compact) document.getElementById("wrap").classList.add("compact");
const GX=D.compact?122:165, GY=140, PADX=D.compact?16:40, PADY=D.compact?24:(D.nodes.some(n=>n.y<0)?90:60), W=D.compact?112:132;
const stage=document.getElementById("stage"), svg=document.getElementById("edges"), canvas=document.getElementById("canvas");
document.getElementById("rt").textContent=D.runTitle;
const ys=D.nodes.map(n=>n.y), minY=Math.min(...ys);
const pos={}; D.nodes.forEach(n=>{pos[n.id]={x:PADX+n.x*GX, y:PADY+(n.y-minY)*GY}});
const maxX=Math.max(...D.nodes.map(n=>pos[n.id].x))+W+PADX, maxY=Math.max(...D.nodes.map(n=>pos[n.id].y))+150;
stage.style.width=maxX+"px"; stage.style.height=maxY+"px"; svg.setAttribute("width",maxX); svg.setAttribute("height",maxY);
const skip=new Set((D.run&&D.run.skip)||[]);
const els={};
const esc=s=>String(s??"").replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
D.nodes.forEach(n=>{
  const d=document.createElement("div"); d.className="node "+n.kind; d.tabIndex=0; d.setAttribute("role","button");
  d.style.left=pos[n.id].x+"px"; d.style.top=pos[n.id].y+"px";
  const live=D.live[n.id];
  d.innerHTML=`<div class="box"><svg viewBox="0 0 24 24">${D.icons[n.icon]||""}</svg><span class="badge">✓</span><span class="spin"></span></div>
  <div class="tt">${esc(n.title)}</div><div class="st">${esc(n.sub)}</div>${live?`<div class="lv" title="${esc(live)}">${esc(live)}</div>`:""}`;
  d.onclick=e=>{e.stopPropagation();select(n.id)}; d.onkeydown=e=>{if(e.key==="Enter"||e.key===" "){e.preventDefault();select(n.id)}};
  stage.appendChild(d); els[n.id]=d;
});
const port=(id,side)=>({x:pos[id].x+W/2+(side==="out"?40:-40), y:pos[id].y+38});
const edgeEls=[];
D.edges.forEach(([a,b,label,style])=>{
  const p=document.createElementNS("http://www.w3.org/2000/svg","path"); let dpath, lx, ly;
  if(style==="loop"){
    const s={x:pos[a].x+W/2}, t={x:pos[b].x+W/2};
    const top=Math.min(pos[a].y,pos[b].y)-40;
    dpath=`M${s.x},${pos[a].y-2} C${s.x},${top-90} ${t.x},${top-90} ${t.x},${pos[b].y-2}`; lx=(s.x+t.x)/2; ly=top-60;
  } else {
    const s=port(a,"out"), t=port(b,"in"), dx=Math.max(40,(t.x-s.x)/2);
    dpath=`M${s.x},${s.y} C${s.x+dx},${s.y} ${t.x-dx},${t.y} ${t.x},${t.y}`; lx=(s.x+t.x)/2; ly=(s.y+t.y)/2-8;
  }
  p.setAttribute("d",dpath); p.setAttribute("class","edge"+(style==="loop"?" loop":"")); svg.appendChild(p);
  let tx=null;
  const txt=label==="studies"||label==="citations"? (D.run&&D.run.counts&&D.run.counts[label]) : null;
  if(txt){tx=document.createElementNS("http://www.w3.org/2000/svg","text"); tx.setAttribute("x",lx); tx.setAttribute("y",ly);
    tx.setAttribute("text-anchor","middle"); tx.setAttribute("class","elabel"); tx.textContent=txt; svg.appendChild(tx);}
  edgeEls.push({a,b,p,tx,loop:style==="loop"});
});
function applySkip(){D.nodes.forEach(n=>els[n.id].classList.toggle("off",skip.has(n.id)));
  edgeEls.forEach(e=>e.p.classList.toggle("off",skip.has(e.a)||skip.has(e.b)));}
applySkip();
function select(id){
  if(D.compact){const n=D.nodes.find(x=>x.id===id);Object.values(els).forEach(e=>e.classList.remove("sel"));els[id].classList.add("sel");
    document.getElementById("msg").textContent=`${n.title} · ${n.tool} · ${n.what}`;document.getElementById("tm").textContent="";
    clearTimeout(window._back);window._back=setTimeout(showState,6000);return;}
  Object.values(els).forEach(e=>e.classList.remove("sel")); els[id].classList.add("sel");
  const n=D.nodes.find(x=>x.id===id), v=(D.run&&D.run.values&&D.run.values[id])||null, live=D.live[id];
  const rows=v?Object.entries(v).map(([k,x])=>`<tr><td>${esc(k)}</td><td>${esc(x)}</td></tr>`).join(""):"";
  document.getElementById("panel").innerHTML=`<div class="cols"><div><h3>${esc(n.title)}</h3><div class="hint">${esc(n.sub)}</div>
   <div class="k">What happens</div>${esc(n.what)}<div class="k">Tool</div>${esc(n.tool)}<div class="k">Code</div><code>${esc(n.code)}</code></div>
   <div><div class="k">In this run</div>${skip.has(id)?'<span class="hint">Not used in this run.</span>':(rows?`<table>${rows}</table>`:'<span class="hint">Nothing recorded for this step.</span>')}
   ${live?`<div class="k">Live</div>${esc(live)}`:""}</div></div>`;
}
// order for the replay: follow edges from the triggers that are used
function order(){const indeg={},out={};D.nodes.forEach(n=>{indeg[n.id]=0;out[n.id]=[]});
  edgeEls.filter(e=>!e.loop).forEach(e=>{out[e.a].push(e.b);indeg[e.b]++});
  const q=D.nodes.filter(n=>indeg[n.id]===0).map(n=>n.id), res=[];
  while(q.length){const x=q.shift();res.push(x);out[x].forEach(y=>{if(--indeg[y]===0)q.push(y)})} return res.filter(x=>!skip.has(x));}
let timers=[];
function reset(){timers.forEach(clearTimeout);timers=[];Object.values(els).forEach(e=>e.classList.remove("active","done"));
  edgeEls.forEach(e=>{e.p.classList.remove("on");if(e.tx)e.tx.classList.remove("on")});svg.querySelectorAll(".dotmove").forEach(x=>x.remove());}
function pulse(e){const c=document.createElementNS("http://www.w3.org/2000/svg","circle");c.setAttribute("r","5");c.setAttribute("class","dotmove");
  const len=e.p.getTotalLength();svg.appendChild(c);const t0=performance.now();
  (function f(t){const k=Math.min(1,(t-t0)/450),pt=e.p.getPointAtLength(len*k);c.setAttribute("cx",pt.x);c.setAttribute("cy",pt.y);if(k<1)requestAnimationFrame(f);else c.remove()})(t0);}
function play(){reset();const seq=order(),reduce=matchMedia("(prefers-reduced-motion: reduce)").matches,step=reduce?120:700;
  seq.forEach((id,i)=>{timers.push(setTimeout(()=>{els[id].classList.add("active");select(id)},i*step));
    timers.push(setTimeout(()=>{els[id].classList.remove("active");els[id].classList.add("done");
      edgeEls.filter(e=>e.a===id&&!e.loop&&!skip.has(e.b)).forEach(e=>{e.p.classList.add("on");if(e.tx)e.tx.classList.add("on");if(!reduce)pulse(e)})},i*step+step*0.75))});}
document.getElementById("play").onclick=play; document.getElementById("reset").onclick=()=>{reset();applySkip()};
// pan and zoom
let sc=1,ox=0,oy=0;function apply(){stage.style.transform=`translate(${ox}px,${oy}px) scale(${sc})`}
function fit(){const w=canvas.clientWidth,h=canvas.clientHeight-(D.compact?0:40);sc=Math.min(1.1,w/maxX,h/maxY);ox=(w-maxX*sc)/2;oy=Math.max(4,(h-maxY*sc)/2);apply()}
document.getElementById("zin").onclick=()=>{sc=Math.min(2,sc*1.2);apply()};document.getElementById("zout").onclick=()=>{sc=Math.max(.3,sc/1.2);apply()};
document.getElementById("zfit").onclick=fit;
let drag=null;canvas.addEventListener("pointerdown",e=>{if(e.target.closest(".node,button"))return;drag={x:e.clientX-ox,y:e.clientY-oy};canvas.style.cursor="grabbing"});
addEventListener("pointermove",e=>{if(drag){ox=e.clientX-drag.x;oy=e.clientY-drag.y;apply()}});addEventListener("pointerup",()=>{drag=null;canvas.style.cursor="grab"});
canvas.addEventListener("wheel",e=>{if(!e.ctrlKey&&!e.metaKey)return;e.preventDefault();sc=Math.max(.3,Math.min(2,sc*(e.deltaY<0?1.1:0.9)));apply()},{passive:false});
function showState(){const S=D.state;if(!S)return;Object.values(els).forEach(e=>e.classList.remove("sel"));
  const strip=document.getElementById("strip");strip.className=S.status;const m=document.getElementById("msg");m.textContent=S.message;m.title=S.message;}
if(D.state){const S=D.state;
  S.done.forEach(id=>els[id]&&els[id].classList.add("done"));
  if(S.active&&els[S.active])els[S.active].classList.add("active");
  if(S.failed&&els[S.failed])els[S.failed].classList.add("failed"),els[S.failed].querySelector(".badge").textContent="!";
  const lit=new Set(S.done);edgeEls.forEach(e=>{if(lit.has(e.a)&&(lit.has(e.b)||e.b===S.active||e.b===S.failed))e.p.classList.add("on")});
  showState();
  if(S.status==="running"&&S.since){const tm=document.getElementById("tm");
    const tick=()=>{if(!document.getElementById("msg").textContent.startsWith(S.message.slice(0,10)))return;
      tm.textContent=Math.max(0,Math.round((Date.now()-S.since)/1000))+" s";};tick();setInterval(tick,1000);}
}
new ResizeObserver(()=>fit()).observe(canvas);fit();
</script></body></html>"""


# ------------------------------------------------------------------ live view per automation
SCHEDULE_PATH = ["cron", "actions", "due", "kb", "claude", "check", "layout", "CHANNEL", "log"]
MANUAL_PATH = ["manual", "kb", "claude", "check", "layout", "CHANNEL", "log"]
STALE_MINUTES = 10


def _epoch_ms(ts) -> int:
    dt = _parse(ts)
    return int(dt.timestamp() * 1000) if dt else 0


def automation_state(sub: dict, last: dict = None, live_step: str = None, live_since: int = 0) -> dict:
    """Which steps of this automation are done, running or failed. live_step comes from a run in this session,
    last is the newest delivery row of the automation (also written live by the scheduler on GitHub)."""
    channel = sub.get("channel") if sub.get("channel") in ("telegram", "teams", "whatsapp") else "email"
    if channel == "whatsapp" and not sub.get("wa_number") and str(sub.get("whatsapp") or "").lstrip("-").isdigit():
        channel = "telegram"  # old automations
    now = schedule.now_utc()
    if live_step:
        trigger, status, step, since = "manual", "running", live_step, live_since
    elif last:
        trigger, status = last.get("trigger") or "schedule", last.get("status")
        detail = last.get("detail") or ""
        step = detail.split(":", 1)[1] if status == "running" and detail.startswith("running:") else None
        since = _epoch_ms(last.get("created_at"))
        started = _parse(last.get("created_at"))
        if status == "running" and started and now - started > timedelta(minutes=STALE_MINUTES):
            status, detail = "failed", "The run stopped without a result."
    else:
        trigger, status, step, since = "schedule", None, None, 0
    due = sub.get("active") and _parse(sub.get("next_run_at")) and _parse(sub["next_run_at"]) <= now
    if due and status != "running":  # waiting for cron-job.org to start the scheduler
        trigger, status, step = "schedule", "waiting", "cron"
    path = [channel if x == "CHANNEL" else x for x in (MANUAL_PATH if trigger == "manual" else SCHEDULE_PATH)]
    done, active, failed = [], None, None
    if status == "sent":
        done, msg = path, f"Last run {_local(last.get('created_at'))}: delivered by {llm.CHANNELS.get(channel, channel)}."
    elif status == "running":
        step = step if step in path else path[0]
        done, active = path[:path.index(step)], step
        msg = f"Running now: {next(n['title'] for n in WORKFLOWS['briefing']['nodes'] if n['id'] == step)}"
    elif status == "waiting":
        active = "cron"
        msg = "Due now. The scheduler checks every 10 minutes and starts this run."
    elif status == "failed":
        detail = (last or {}).get("detail") or ""
        titles = {n["title"]: n["id"] for n in WORKFLOWS["briefing"]["nodes"]}
        failed = next((titles[t] for t in titles if detail.startswith(t + ":")), None)
        failed = failed if failed in path else path[-1]
        done = path[:path.index(failed)]
        msg = f"Last run failed. {detail}"
    else:
        nxt = schedule.local_str(sub.get("next_run_at")) if sub.get("active") else "paused"
        msg = f"Not run yet. Next scheduled run: {nxt}."
    return {"path": path, "done": done, "active": active, "failed": failed, "since": since, "message": msg,
            "status": status or "idle"}


def automation_labels(sub: dict) -> dict:
    topics = ", ".join(sub.get("topics") or []) or "All topics"
    nxt = schedule.local_str(sub.get("next_run_at")) if sub.get("active") else "paused"
    return {"cron": f"next {nxt}", "due": "this automation", "kb": topics, "claude": llm.FORMATS.get(sub.get("format"), ""),
            "email": "your inbox", "telegram": "your Telegram chat", "teams": "your Teams channel",
            "whatsapp": "your WhatsApp", "manual": "button below"}


def build_live_html(sub: dict, state: dict, dark: bool) -> str:
    nodes = {n["id"]: n for n in WORKFLOWS["briefing"]["nodes"]}
    path = state["path"]
    live_nodes = [{**nodes[nid], "x": i, "y": 0} for i, nid in enumerate(path)]
    edges = [[a, b] for a, b in zip(path, path[1:])]
    data = {"nodes": live_nodes, "edges": edges, "live": automation_labels(sub), "run": None, "icons": ICONS,
            "dark": dark, "runTitle": "", "compact": True, "state": state}
    return TEMPLATE.replace("__DATA__", json.dumps(data, ensure_ascii=False).replace("</", "<\\/"))
