"""Runs one automation: pick articles, let the model write, deliver, log."""
from datetime import timedelta

from . import brief, channels, kb, llm, schedule, store

FOCUS_COUNT = {"report": 3, "onepager": 3, "insights": 2, "linkedin": 1}
# A scheduled send that failed because a channel was briefly unreachable stays due for this long,
# so the next scheduler runs try it again instead of skipping it until the next regular date.
RETRY_WINDOW = timedelta(minutes=45)


def pick_focus(sub: dict) -> tuple:
    """Rotates through the fixed knowledge base so every issue covers different articles."""
    pool = kb.by_topics(sub.get("topics") or [])
    if not pool:
        raise RuntimeError("No articles in the knowledge base for the selected topics.")
    n = min(FOCUS_COUNT.get(sub["format"], 2), len(pool))
    covered = [i for i in (sub.get("covered_ids") or []) if i in {a["id"] for a in pool}]
    fresh = [a for a in pool if a["id"] not in covered]
    if len(fresh) < n:  # end of a cycle: finish the remaining articles, then start again from the top
        refill = [a for a in pool if a not in fresh][: n - len(fresh)]
        focus = fresh + refill
        return focus, [a["id"] for a in refill]
    focus = fresh[:n]
    return focus, covered + [a["id"] for a in focus]


def title_for(sub: dict) -> str:
    topics = sub.get("topics") or []
    scope = ", ".join(topics) if topics else "Consumer psychology"
    return f"{llm.FORMATS[sub['format']]}: {scope}"


def _noop(step: str):
    pass


def compose(sub: dict, step=_noop) -> dict:
    step("kb")
    focus, covered = pick_focus(sub)
    trace = {"topics": sub.get("topics") or ["All topics"], "pool": len(kb.by_topics(sub.get("topics") or [])),
             "sources": [a["id"] for a in focus], "format": llm.FORMATS[sub["format"]]}
    brief_data = None
    step("claude")
    if sub["format"] in llm.BRIEF_TASKS:
        try:
            brief_data = llm.generate_brief(sub["format"], sub.get("topics") or [], focus, sub.get("user_name", ""), trace)
        except (ValueError, RuntimeError) as err:
            trace["layout_fallback"] = str(err)[:120]
    if not brief_data:
        body = llm.generate(sub["format"], sub["channel"], sub.get("topics") or [], focus, sub.get("user_name", ""), trace)
    step("check")  # citations were checked inside llm; this marks the step for the live view
    step("layout")
    if brief_data:
        body = brief.to_markdown(brief_data)
    sources = [{"id": a["id"], "apa": kb.reference(a), "apa_html": kb.reference(a, "html"),
                "apa_md": kb.reference(a, "md")} for a in focus]
    return {"body": body, "sources": sources, "covered": covered, "title": title_for(sub), "trace": trace,
            "brief": brief_data}


def _pdf(sub: dict, piece: dict):
    """The meeting one-pager as an attachment (only for that format and when a structured brief exists)."""
    if sub["format"] != "onepager" or not piece.get("brief"):
        return None
    from . import onepager

    name = "RetailMind_one-pager_" + "_".join(t.split()[0] for t in (sub.get("topics") or ["All"]))[:40] + ".pdf"
    return name, onepager.build_pdf(piece["brief"], piece["title"], sub.get("topics") or [], piece["sources"])


def _email(sub: dict, piece: dict, note: str = "") -> str:
    link = channels.briefing_url(piece.get("delivery_id", ""))
    plain, html_body = channels.build_email(piece["title"], note + piece["body"], piece["sources"], sub["format"],
                                            piece.get("brief"), sub.get("topics") or [], note, link)
    pdf = _pdf(sub, piece)
    attachments = [(pdf[0], pdf[1], "application/pdf")] if pdf else None
    return channels.send_email(sub["email"], f"RetailMind AI | {piece['title']}", plain, html_body, attachments)


FALLBACK_NOTE = ("This was meant for {channel}, but your {channel} is not connected. Connect it in the RetailMind app "
                 "(sidebar, Channels) to receive the next issue there.\n\n")


def effective_channel(sub: dict) -> str:
    """Email, Telegram or Teams. Old automations saved as "whatsapp" go to Telegram if a chat is connected
    (the database column called whatsapp holds the Telegram chat id), otherwise to email."""
    channel = sub.get("channel")
    if channel in ("email", "telegram", "teams"):
        return channel
    if str(sub.get("whatsapp") or "").lstrip("-").isdigit():
        return "telegram"
    return "email"


def deliver(sub: dict, piece: dict, step=_noop) -> str:
    channel = effective_channel(sub)
    step("switch")
    step(channel)
    link = channels.briefing_url(piece.get("delivery_id", ""))
    try:
        if channel == "telegram":
            label = "Based on (APA 7)" if sub["format"] == "linkedin" else "References (APA 7)"
            lines = "\n\n".join(s["apa"] for s in piece["sources"])
            head = "*RetailMind AI*\n" + ("Your LinkedIn post draft\n\n" if sub["format"] == "linkedin" else "\n")
            # the database column is still called "whatsapp"; it holds the Telegram chat id
            text = brief.to_telegram(piece["brief"]) if piece.get("brief") else piece["body"]
            result = channels.send_telegram(sub.get("whatsapp", ""), f"{head}{text}\n\n*{label}*\n{lines}\n\n{channels.AI_NOTE}")
            pdf = _pdf(sub, piece)
            if pdf:
                try:
                    channels.send_telegram_document(sub.get("whatsapp", ""), pdf[0], pdf[1], "Meeting one-pager (PDF)")
                except Exception as exc:  # the briefing itself already arrived; a retry would send it twice
                    result += f" (PDF could not be attached: {str(exc)[:150]})"
            return result
        if channel == "teams":
            if piece.get("brief"):
                card = brief.to_adaptive_card(piece["brief"], piece["title"], sub.get("topics") or [], piece["sources"], link)
            else:
                card = {"type": "AdaptiveCard", "version": "1.4", "body": [
                    {"type": "TextBlock", "text": f"RETAILMIND AI · {piece['title'].upper()}", "size": "Small",
                     "weight": "Bolder", "color": "Good"},
                    {"type": "TextBlock", "text": piece["body"][:2500], "wrap": True}],
                    "actions": [{"type": "Action.OpenUrl", "title": "Read the full briefing", "url": link}]}
            return channels.send_teams(sub.get("teams_webhook", ""), card)
    except (channels.TelegramNotConnected, channels.TeamsNotConnected) as exc:
        name = llm.CHANNELS.get(channel, channel)
        _email(sub, piece, FALLBACK_NOTE.format(channel=name))
        return f"{name} not connected, delivered by email instead. ({exc})"
    return _email(sub, piece)


def _still_in_window(sub: dict) -> bool:
    """True while the planned send time is less than RETRY_WINDOW ago."""
    try:
        return schedule.now_utc() - schedule.parse(sub["next_run_at"]) <= RETRY_WINDOW
    except (KeyError, TypeError, ValueError):
        return False


STEP_TITLES = {"kb": "Pick studies", "claude": "Write briefing", "check": "Evidence check", "layout": "Build layout",
               "switch": "Route by channel", "email": "Email", "telegram": "Telegram", "teams": "Microsoft Teams",
               "log": "Log delivery"}


def run(sub: dict, trigger: str = "schedule", progress=None) -> dict:
    """trigger is 'schedule' (moves the schedule forward) or 'manual' (Send now button).
    progress(step) is called at every step; the current step is also written to the delivery row,
    so the app can show scheduled runs live as well."""
    piece, status, detail = None, "sent", ""
    retry_later = False
    current = {"step": "kb"}
    run_id = None
    try:
        run_id = store.start_delivery({
            "subscription_id": sub.get("id"), "email": sub["email"], "channel": sub["channel"], "format": sub["format"],
            "topics": sub.get("topics") or [], "trigger": trigger, "status": "running", "detail": "running:kb", "content": "",
        })
    except Exception:
        run_id = None  # live status is optional; the run itself must still happen

    def step(name: str):
        current["step"] = name
        if progress:
            progress(name)
        if run_id:
            try:
                store.update_delivery(run_id, {"detail": f"running:{name}"})
            except Exception:
                pass

    try:
        piece = compose(sub, step)
        piece["delivery_id"] = run_id or ""
        detail = deliver(sub, piece, step)
    except Exception as exc:  # one failing automation must not stop the others
        status = "failed"
        detail = f"{STEP_TITLES.get(current['step'], 'Run')}: {str(exc)[:380]}"
        retry_later = trigger == "schedule" and isinstance(exc, channels.TemporaryDeliveryError) and _still_in_window(sub)

    if piece:
        piece["trace"].update(channel=llm.CHANNELS.get(effective_channel(sub), sub["channel"]), delivery=detail, status=status)
    changes = {}
    if status == "sent":
        changes["covered_ids"] = piece["covered"]
        changes["last_run_at"] = schedule.iso(schedule.now_utc())
    if trigger == "schedule" and retry_later:
        detail += " Will try again at the next scheduler run."
    elif trigger == "schedule":
        changes["next_run_at"] = schedule.iso(schedule.next_run(sub))
    if changes and sub.get("id"):
        store.update_subscription(sub["id"], changes)
    if piece:
        try:
            from . import feedback
            ids = [s["id"] for s in piece["sources"]]
            store.log_interaction({
                "email": sub["email"], "kind": "delivery", "question": piece["title"], "answer": piece["body"],
                "cited_ids": ids, "topics": sub.get("topics") or feedback.topics_of(ids), "format": sub["format"],
                "channel": sub["channel"], "model": llm.model_name(), "latency_ms": piece["trace"].get("latency_ms"),
                **feedback.metrics(piece["body"], ids),
            })
        except Exception:
            pass  # analytics must never block a delivery
    step("log")
    content = ""
    if piece:
        refs = "\n\n".join(src["apa_md"] for src in piece["sources"])
        content = f"{piece['body']}\n\n**References (APA 7)**\n\n{refs}"
    final = {"status": status, "detail": detail, "content": content}
    try:
        if run_id:
            store.update_delivery(run_id, final)
        else:
            store.log_delivery({
                "subscription_id": sub.get("id"), "email": sub["email"], "channel": sub["channel"],
                "format": sub["format"], "topics": sub.get("topics") or [], "trigger": trigger, **final,
            })
    except Exception as exc:
        detail += f" (log failed: {exc})"
    return {"status": status, "detail": detail, "piece": piece}
