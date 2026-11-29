"""Knowledge base: reads the curated, peer reviewed articles from knowledge_base.xlsx.

All references are formatted in APA 7 with a DOI link.
"""
import html
import os
import re
import time
from functools import lru_cache

from openpyxl import load_workbook

KB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "knowledge_base.xlsx")

COLUMNS = {
    "id": "ID",
    "topic": "Topic",
    "title": "Title",
    "authors": "Authors",
    "year": "Year",
    "journal": "Journal",
    "doi": "DOI",
    "mechanism": "Mechanism",
    "findings": "Key findings",
    "method": "Method and sample",
    "limitations": "Limitations",
    "relevance": "Practical relevance (hypothesis)",
    "checked_by": "Checked by",
}
OPTIONAL = {"volume": "Volume", "issue": "Issue", "pages": "Pages", "url": "Source link"}

ID_RE = r"R\d{2,3}"


@lru_cache(maxsize=1)
def _load(mtime: float):
    wb = load_workbook(KB_PATH, read_only=True, data_only=True)
    ws = wb["Articles"]
    rows = list(ws.iter_rows(values_only=True))
    header = [str(h).strip() if h else "" for h in rows[0]]
    idx = {key: header.index(label) for key, label in {**COLUMNS, **OPTIONAL}.items() if label in header}
    missing = [label for key, label in COLUMNS.items() if key not in idx]
    if missing:
        raise ValueError(f"knowledge_base.xlsx is missing columns: {', '.join(missing)}")
    articles = []
    for row in rows[1:]:
        if not row or not row[idx["id"]] or not row[idx["title"]]:
            continue
        a = {k: ("" if row[i] is None else str(row[i]).strip()) for k, i in idx.items()}
        for key in OPTIONAL:
            a.setdefault(key, "")
        for key in ("year", "volume", "issue"):
            a[key] = a[key][:-2] if a[key].endswith(".0") else a[key]
        a["doi"] = re.sub(r"^https?://(dx\.)?doi\.org/", "", a["doi"])
        a["checked"] = bool(a["checked_by"]) and "not yet" not in a["checked_by"].lower()
        articles.append(a)
    wb.close()
    return tuple(articles)


_EXTRA = {"at": 0.0, "rows": []}
EXTRA_TTL = 60  # seconds; sources added in the app are re-read at most once a minute


_COMPANY = [(r"\b(?:a |the )?REWE Bonus\b", "a loyalty programme"), (r"\b(?:the )?REWE app\b", "a retailer app"),
            (r"\bREWE's\b", "a retailer's"), (r"\b(?:for|at) REWE\b", "for retailers"), (r"\bREWE\b", "the retailer")]


def _generic(text: str) -> str:
    """Older sources added in the app were written for REWE; the target group is now marketing leadership teams."""
    for pattern, repl in _COMPANY:
        text = re.sub(pattern, repl, text)
    return re.sub(r"(^|[.!?]\s+)(the retailer|a retailer|a loyalty|for retailers)",
                  lambda m: m.group(1) + m.group(2)[0].upper() + m.group(2)[1:], text)


def _clean_added(a: dict) -> dict:
    out = {k: str(a.get(k) or "").strip() for k in list(COLUMNS) + list(OPTIONAL)}
    out["id"] = a["id"]
    out["doi"] = re.sub(r"^https?://(dx\.)?doi\.org/", "", out["doi"])
    for key in ("relevance", "findings", "mechanism", "limitations", "method"):
        out[key] = _generic(out[key])
    out["topic"] = topic_name(out["topic"])
    out["checked_by"] = out["checked_by"] or f"Added in the app by {a.get('added_by') or 'the team'}"
    out["checked"] = str(a.get("verified")).lower() == "true"
    out["source"] = "app"
    out["added_by"] = a.get("added_by", "")
    return out


def added_articles(force: bool = False) -> list:
    """Sources the team added in the app (stored in the database). Empty if storage is not reachable."""
    if force or time.time() - _EXTRA["at"] > EXTRA_TTL:
        try:
            from . import store

            _EXTRA["rows"] = [_clean_added(a) for a in store.list_articles() if a.get("id") and a.get("title")]
        except Exception:
            _EXTRA["rows"] = _EXTRA["rows"] if _EXTRA["at"] else []
        _EXTRA["at"] = time.time()
    return list(_EXTRA["rows"])


def refresh():
    added_articles(force=True)


def all_articles() -> list:
    """Everything, including sources added in the app that have not passed the checks (for the knowledge base page)."""
    base = list(_load(os.path.getmtime(KB_PATH)))
    known = {a["id"] for a in base}
    return base + [a for a in added_articles() if a["id"] not in known]


def articles() -> list:
    """The sources RetailMind works with: the curated studies plus added sources that passed every check."""
    return [a for a in all_articles() if a.get("source") != "app" or a["checked"]]


def next_id() -> str:
    numbers_used = [int(a["id"][1:]) for a in all_articles() if re.fullmatch(ID_RE, a["id"])]
    return f"R{(max(numbers_used) + 1) if numbers_used else 1:02d}"


def compact_ids() -> int:
    """Closes gaps after a source added in the app was removed: R46 becomes R45 and so on.
    Automations that remember which studies they already sent are updated too. Returns the number renamed."""
    from . import store

    items = all_articles()
    fixed = [int(a["id"][1:]) for a in items if a.get("source") != "app" and re.fullmatch(ID_RE, a["id"])]
    added = sorted((int(a["id"][1:]), a["id"]) for a in items if a.get("source") == "app" and re.fullmatch(ID_RE, a["id"]))
    expected = (max(fixed) if fixed else 0) + 1
    mapping = {}
    for number, old in added:
        new = f"R{expected:02d}"
        if number != expected:
            store.rename_article(old, new)
            mapping[old] = new
        expected += 1
    if mapping:
        for sub in store.covered_ids_all():
            ids = sub.get("covered_ids") or []
            if any(i in mapping for i in ids):
                store.update_subscription(sub["id"], {"covered_ids": [mapping.get(i, i) for i in ids]})
        refresh()
    return len(mapping)


def find_duplicate(doi: str, title: str) -> dict:
    doi = re.sub(r"^https?://(dx\.)?doi\.org/", "", (doi or "").strip()).lower()
    norm = lambda t: re.sub(r"[^a-z0-9]", "", (t or "").lower())
    for a in all_articles():
        if doi and a["doi"].lower() == doi:
            return a
        if title and norm(a["title"]) == norm(title):
            return a
    return {}


def by_id() -> dict:
    return {a["id"]: a for a in all_articles()}


def ordered() -> list:
    """Articles in APA 7 reference-list order: first author's surname, then year, then title.
    (The original IDs were assigned alphabetically; sources added later get the next free ID.)"""
    def key(a):
        names = [x.lower() for x in _authors(a)]  # surname first, then initials, then co-authors (APA 7)
        return (names, a["year"], a["title"].lower())

    return sorted(articles(), key=key)


def numbers() -> dict:
    """Running number of each article in the alphabetical reference list (1, 2, 3 ...)."""
    return {a["id"]: n for n, a in enumerate(ordered(), 1)}


# Topics are named "psychological mechanism & marketing field". Old names still work (automations, saved sources).
TOPIC_RENAMES = {
    "Nudging & Healthy Choices": "Choice Architecture & Healthy Choices",
    "Pricing & Promotions": "Price Perception & Promotions",
    "Assortment & Choice": "Choice Overload & Assortment",
    "Private Labels": "Brand Trust & Private Labels",
    "Sustainability & Green Consumption": "Green Attitudes & Sustainable Choices",
    "Digital & Online Shopping": "Online Shopping Behaviour",
    "Social Media & Influencers": "Social Influence & Influencers",
    "Loyalty & Rewards": "Reward Motivation & Loyalty",
}


def topic_name(name: str) -> str:
    return TOPIC_RENAMES.get(name, name)


def migrate_topics() -> int:
    """Gives automations and sources added in the app the current topic names. Returns the number of rows changed."""
    from . import store

    changed = 0
    for sub in store.topics_all():
        old = sub.get("topics") or []
        new = list(dict.fromkeys(topic_name(t) for t in old))
        if new != old:
            store.update_subscription(sub["id"], {"topics": new})
            changed += 1
    for r in store.list_articles():
        if r.get("topic") in TOPIC_RENAMES:
            data = {k: v for k, v in r.items() if k not in ("id", "added_by", "added_at", "source")}
            data["topic"] = topic_name(r["topic"])
            store.update_article(r["id"], data)
            changed += 1
    if changed:
        refresh()
    return changed


def rename_topic(old: str, new: str) -> int:
    """Renames a topic that only exists in sources added in the app, including automations that use it."""
    from . import store

    changed = 0
    for r in store.list_articles():
        if r.get("topic") == old:
            data = {k: v for k, v in r.items() if k not in ("id", "added_by", "added_at", "source")}
            data["topic"] = new
            store.update_article(r["id"], data)
            changed += 1
    for sub in store.topics_all():
        if old in (sub.get("topics") or []):
            store.update_subscription(sub["id"], {"topics": list(dict.fromkeys(new if t == old else t for t in sub["topics"]))})
    refresh()
    return changed


def fixed_topics() -> set:
    """Topics from the curated Excel file (renamed in the file, not in the app)."""
    return {a["topic"] for a in articles() if a.get("source") != "app"}


def topics() -> list:
    seen = []
    for a in articles():
        if a["topic"] and a["topic"] not in seen:
            seen.append(a["topic"])
    return seen


def by_topics(selected) -> list:
    if not selected:
        return articles()
    wanted = {topic_name(t) for t in selected}
    return [a for a in articles() if a["topic"] in wanted]


# ---------------------------------------------------------------- APA 7
def _authors(a: dict) -> list:
    return [p.strip() for p in a["authors"].split(";") if p.strip()]


def _surname(author: str) -> str:
    return author.split(",")[0].strip()


def intext(a: dict) -> str:
    """APA 7 parenthetical citation without brackets, e.g. 'Fasolo et al., 2009'."""
    names = [_surname(x) for x in _authors(a)]
    if not names:
        who = "Unknown"
    elif len(names) == 1:
        who = names[0]
    elif len(names) == 2:
        who = f"{names[0]} & {names[1]}"
    else:
        who = f"{names[0]} et al."
    return f"{who}, {a['year']}"


def short_cite(a: dict) -> str:
    """Parenthetical APA 7 citation, e.g. '(Fasolo et al., 2009)'."""
    return f"({intext(a)})"


def doi_url(a: dict) -> str:
    return f"https://doi.org/{a['doi']}" if a["doi"] else ""


def _author_list(a: dict) -> str:
    names = _authors(a)
    if len(names) > 20:  # APA 7: first 19, ellipsis, last author
        names = names[:19] + ["…", names[-1]]
        return ", ".join(names[:-2]) + ", … " + names[-1]
    if not names:
        return "[Authors]"
    if len(names) == 1:
        return names[0]
    return ", ".join(names[:-1]) + ", & " + names[-1]


def reference(a: dict, style: str = "plain") -> str:
    """APA 7 reference. style: 'plain', 'md' (Markdown italics) or 'html'."""
    def it(text):
        if style == "md":
            return f"*{text}*"
        if style == "html":
            return f"<i>{html.escape(text, quote=False)}</i>"
        return text

    esc = (lambda t: html.escape(t, quote=False)) if style == "html" else (lambda t: t)
    authors = _author_list(a)
    if not authors.endswith("."):
        authors += "."
    title = a["title"].rstrip(".")
    title_end = "" if title.endswith(("?", "!")) else "."
    source = it(a["journal"])
    if a["volume"]:
        source += ", " + it(a["volume"])
        if a["issue"]:
            source += f"({esc(a['issue'])})"
    if a["pages"]:
        source += ", " + esc(a["pages"])
    ref = f"{esc(authors)} ({a['year']}). {esc(title)}{title_end} {source}."
    url = doi_url(a)
    if url:
        ref += f' <a href="{url}">{url}</a>' if style == "html" else f" {url}"
    return ref


def apply_citations(text: str, allowed=None, stats: dict = None) -> tuple:
    """Replaces id citations like [R03] or [R03, R07] with APA 7 in-text citations.

    Returns (new_text, cited_ids). Unknown ids are removed rather than shown."""
    lookup = by_id()
    allowed = set(allowed) if allowed is not None else set(lookup)
    cited = []
    # merge neighbouring brackets: [R01][R02] or [R01] [R02] -> [R01, R02]
    text = re.sub(rf"({ID_RE})\]\s*\[(?={ID_RE})", r"\1, ", text)

    removed = []

    def repl(match):
        found = re.findall(ID_RE, match.group(1))
        removed.extend(i for i in found if i not in lookup or i not in allowed)
        ids = [i for i in found if i in lookup and i in allowed]
        if not ids:
            return ""
        for i in ids:
            if i not in cited:
                cited.append(i)
        unique = sorted(dict.fromkeys(ids), key=lambda i: (intext(lookup[i]).lower()))  # APA 7: alphabetical
        return "(" + "; ".join(intext(lookup[i]) for i in unique) + ")"

    text = re.sub(rf"\[({ID_RE}(?:\s*[,;]\s*{ID_RE})*)\]", repl, text)
    text = re.sub(r"\(([^()]*)\)\s*\((?=[A-Z][^()]*, \d{4}\))", r"(\1; ", text)  # (A, 2009) (B, 2011) -> (A, 2009; B, 2011)
    text = re.sub(r" +([.,;:])", r"\1", text)
    if stats is not None:
        stats["citations_kept"] = len(cited)
        stats["citations_removed"] = len(removed)
    return text, cited


def for_prompt(items) -> str:
    blocks = []
    for a in items:
        blocks.append(
            f"<article id=\"{a['id']}\">\n"
            f"Citation: {short_cite(a)}, {a['journal']}\n"
            f"Title: {a['title']}\n"
            f"Topic: {a['topic']}\n"
            f"Mechanism: {a['mechanism']}\n"
            f"Key findings: {a['findings']}\n"
            f"Method and sample: {a['method']}\n"
            f"Limitations: {a['limitations']}\n"
            f"Practical relevance (team hypothesis, not a study result): {a['relevance']}\n"
            f"</article>"
        )
    return "\n\n".join(blocks)
