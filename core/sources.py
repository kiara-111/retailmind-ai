"""Adding sources to the knowledge base: read a PDF, find its DOI, fetch the reference data from Crossref,
let Claude draft the summary fields from the article text, and format everything in APA 7.
The PDF itself is never stored, only the short summary and the reference."""
import io
import json
import re

import requests

from . import config, kb, llm

CROSSREF = "https://api.crossref.org/works"
DOI_RE = re.compile(r"\b(10\.\d{4,9}/[^\s\"<>]+)", re.I)
FIELDS = ["title", "authors", "year", "journal", "volume", "issue", "pages", "doi", "topic", "mechanism", "findings",
          "method", "limitations", "relevance"]
REQUIRED = ["title", "authors", "year", "journal", "topic", "findings"]


def _headers() -> dict:
    mail = config.get("SMTP_USER") or "retailmind.cbs@gmail.com"
    return {"User-Agent": f"RetailMindAI/1.0 (student prototype; mailto:{mail})"}


# ---------------------------------------------------------------- PDF
def pdf_text(data: bytes, max_pages: int = 30) -> str:
    from pypdf import PdfReader

    reader = PdfReader(io.BytesIO(data))
    parts = []
    for page in reader.pages[:max_pages]:
        try:
            parts.append(page.extract_text() or "")
        except Exception:
            continue
    text = re.sub(r"[ \t]+", " ", "\n".join(parts))
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def find_doi(text: str) -> str:
    for m in DOI_RE.finditer(text or ""):
        doi = m.group(1).rstrip(".,;:)]}'")
        if "/" in doi and len(doi) > 7:
            return doi
    return ""


# ---------------------------------------------------------------- Crossref
def _initials(given: str) -> str:
    out = []
    for part in re.split(r"\s+", (given or "").strip()):
        if not part:
            continue
        sub = [p for p in part.split("-") if p]
        out.append("-".join(f"{p[0].upper()}." for p in sub))
    return " ".join(out)


def _authors(items: list) -> str:
    names = []
    for a in items or []:
        if a.get("family"):
            ini = _initials(a.get("given", ""))
            names.append(f"{a['family']}, {ini}" if ini else a["family"])
        elif a.get("name"):  # group author
            names.append(a["name"])
    return "; ".join(names)


def _year(msg: dict) -> str:
    for key in ("published-print", "published-online", "issued", "published"):
        parts = (msg.get(key) or {}).get("date-parts") or []
        if parts and parts[0] and parts[0][0]:
            return str(parts[0][0])
    return ""


def _strip_jats(text: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", text or "")).strip()


def from_crossref(msg: dict) -> dict:
    pages = (msg.get("page") or "").replace("-", "–")
    if not pages and msg.get("article-number"):
        pages = f"Article {msg['article-number']}"
    return {
        "title": _strip_jats((msg.get("title") or [""])[0]),
        "authors": _authors(msg.get("author")),
        "year": _year(msg),
        "journal": _strip_jats((msg.get("container-title") or [""])[0]),
        "volume": msg.get("volume", ""),
        "issue": msg.get("issue", ""),
        "pages": pages,
        "doi": msg.get("DOI", ""),
        "type": msg.get("type", ""),
        "abstract": _strip_jats(msg.get("abstract", "")),
    }


def lookup_doi(doi: str) -> dict:
    doi = re.sub(r"^https?://(dx\.)?doi\.org/", "", doi.strip())
    r = requests.get(f"{CROSSREF}/{requests.utils.quote(doi, safe='/')}", headers=_headers(), timeout=20)
    if r.status_code == 404:
        raise LookupError("Crossref does not know this DOI. Check it or enter the details manually.")
    r.raise_for_status()
    return from_crossref(r.json()["message"])


def search(query: str, rows: int = 6) -> list:
    r = requests.get(CROSSREF, params={"query.bibliographic": query, "rows": rows, "filter": "type:journal-article",
                                       "select": "DOI,title,author,container-title,issued,published-print,"
                                                 "published-online,volume,issue,page,article-number,type,abstract"},
                     headers=_headers(), timeout=20)
    r.raise_for_status()
    return [from_crossref(m) for m in r.json()["message"]["items"] if m.get("title")]


# ---------------------------------------------------------------- Claude drafts the summary fields
ANALYSE = """You prepare a knowledge base entry about one peer reviewed journal article for marketing leadership teams. Use ONLY the article text below. Never add facts, numbers or studies from memory.
If something is not in the text, write "Not reported". Do not use em dashes.

Reply with JSON only:
{"title": "", "authors": "APA style, surname first, initials, separated by semicolons, e.g. Smith, J. A.; Lee, K.",
 "year": "", "journal": "", "volume": "", "issue": "", "pages": "e.g. 12–34 or Article 1234",
 "doi": "only if printed in the text",
 "peer_reviewed": "yes, no or unclear", "peer_review_note": "one short sentence why",
 "topic": "pick the best fitting topic from this list or, only if none fits, a new topic named after the psychological mechanism and the marketing field (e.g. Scarcity Effects & Promotions): TOPICS",
 "mechanism": "the psychological mechanism in one sentence",
 "findings": "2 to 4 sentences with the key results, including numbers that the text reports",
 "method": "design, sample size and setting in 1 to 2 sentences",
 "limitations": "the main limitations in 1 to 2 sentences",
 "relevance": "1 to 2 sentences on what it could mean for a marketing leadership team, worded as a hypothesis"}"""


def analyse(text: str, known: dict = None, topics: list = None) -> dict:
    """Draft of all fields from the article text (or an abstract). Known reference data wins over the draft."""
    known = {k: v for k, v in (known or {}).items() if v}
    prompt = ANALYSE.replace("TOPICS", json.dumps(topics or kb.topics()))
    if known:
        prompt += "\n\nReference data already confirmed by Crossref (keep it): " + json.dumps(
            {k: known[k] for k in ("title", "authors", "year", "journal", "doi") if k in known})
    raw = llm.ask(prompt, [{"role": "user", "content": f"<article_text>\n{text[:24000]}\n</article_text>"}], max_tokens=1600)
    match = re.search(r"\{.*\}", raw, re.S)
    if not match:
        raise RuntimeError("Claude could not read the article. Please fill in the fields manually.")
    data = json.loads(match.group(0))
    draft = {k: llm.clean(str(data.get(k) or "")) for k in FIELDS}
    draft.update({k: v for k, v in known.items() if k in FIELDS})
    draft["peer_reviewed"] = str(data.get("peer_reviewed", "unclear")).lower()
    draft["peer_review_note"] = llm.clean(str(data.get("peer_review_note") or ""))
    return draft


# ---------------------------------------------------------------- checks and APA preview
def preview(draft: dict) -> dict:
    """Like as_article, with placeholders so the APA preview reads well while fields are still empty."""
    a = as_article(draft)
    for key, ph in (("year", "n.d."), ("title", "[Title]"), ("journal", "[Journal]")):
        a[key] = a[key] or ph
    return a


def as_article(draft: dict, article_id: str = "R??") -> dict:
    a = {k: str(draft.get(k) or "").strip() for k in FIELDS}
    a.update(id=article_id, url=str(draft.get("url") or ""), checked_by="", checked=False)
    a["doi"] = re.sub(r"^https?://(dx\.)?doi\.org/", "", a["doi"])
    a["pages"] = a["pages"].replace("-", "–") if re.fullmatch(r"\d+\s*-\s*\d+", a["pages"]) else a["pages"]
    return a


def problems(draft: dict) -> list:
    out = [f"{f.capitalize()} is missing." for f in REQUIRED if not str(draft.get(f) or "").strip()]
    year = str(draft.get("year") or "")
    if year and not re.fullmatch(r"(19|20)\d{2}", year):
        out.append("Year should be a four digit year, e.g. 2021.")
    authors = str(draft.get("authors") or "")
    if authors and "," not in authors:
        out.append("Authors should be written as Surname, Initials and separated by semicolons.")
    doi = str(draft.get("doi") or "")
    if doi and not re.match(r"^(https?://(dx\.)?doi\.org/)?10\.\d{4,9}/\S+$", doi):
        out.append("The DOI does not look valid (it starts with 10.).")
    return out


# ---------------------------------------------------------------- automatic check before a source is accepted
def _norm(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", (text or "").lower()).strip()


def _surnames(authors: str) -> list:
    return [_norm(a.split(",")[0]) for a in re.split(r";", authors or "") if a.strip()]


def verify(draft: dict) -> dict:
    """Checks a new source against Crossref. Returns {"ok": bool, "problems": [...], "checked": "..."}.
    Accepted are journal articles whose DOI exists and whose title, first author and year match what was entered."""
    from difflib import SequenceMatcher

    doi = re.sub(r"^https?://(dx\.)?doi\.org/", "", str(draft.get("doi") or "").strip())
    if not doi:
        return {"ok": False, "problems": ["Add the DOI: the system checks every new source against Crossref by its DOI."]}
    try:
        ref = lookup_doi(doi)
    except LookupError as exc:
        return {"ok": False, "problems": [str(exc)]}
    except Exception as exc:
        return {"ok": False, "problems": [f"Crossref could not be reached for the check ({exc}). Please try again in a minute."]}
    out = []
    if ref.get("type") and ref["type"] != "journal-article":
        out.append(f"Crossref lists this DOI as *{ref['type']}*. The knowledge base takes peer reviewed journal articles only.")
    a, b = _norm(draft.get("title")), _norm(ref.get("title"))
    if a and b and not (a in b or b in a or SequenceMatcher(None, a, b).ratio() >= 0.85):
        out.append(f"The title does not match the DOI. Crossref has: “{ref.get('title')}”.")
    mine, theirs = _surnames(draft.get("authors")), _surnames(ref.get("authors"))
    if mine and theirs and mine[0] not in theirs and theirs[0] not in mine:
        out.append(f"The first author does not match the DOI. Crossref has: {ref.get('authors', '').split(';')[0]}.")
    try:
        if ref.get("year") and abs(int(draft.get("year")) - int(ref["year"])) > 1:
            out.append(f"The year does not match the DOI. Crossref has {ref['year']}.")
    except (TypeError, ValueError):
        pass
    checked = "DOI, title, first author, year and article type match Crossref"
    return {"ok": not out, "problems": out, "checked": checked, "crossref": ref}


SCOPE = """You check whether a journal article belongs in a knowledge base of consumer psychology research for
marketing leadership teams. It belongs if it is empirical research or a research review about how consumers think,
feel, decide or behave (for example perception, attitudes, motivation, social influence, choice, trust, habits) and
it is relevant to marketing, retail, brands, pricing, products, communication or shopping.
It does NOT belong if it is about another field (e.g. microbiology, chemistry, pharmacy, geodesy, education research
without a consumer link) or if it has no research content (publisher's note, erratum, correction, editorial, call for papers).
Reply with JSON only: {"in_scope": true or false, "reason": "one short sentence"}"""


def scope_check(item: dict) -> dict:
    """Asks Claude whether a source is consumer psychology research relevant to marketing."""
    facts = {k: str(item.get(k) or "")[:600] for k in ("title", "journal", "year", "topic", "mechanism", "findings")}
    raw = llm.ask(SCOPE, [{"role": "user", "content": json.dumps(facts, ensure_ascii=False)}], max_tokens=200)
    match = re.search(r"\{.*\}", raw, re.S)
    if not match:
        raise RuntimeError("The topic check gave no clear answer.")
    data = json.loads(match.group(0))
    return {"in_scope": bool(data.get("in_scope")), "reason": llm.clean(str(data.get("reason") or ""))}
