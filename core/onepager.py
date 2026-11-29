"""Meeting one-pager: one printed A4 page per briefing, in the RetailMind look (Chakra Petch, IBM Plex Mono).
Built with reportlab; everything is shrunk to fit if a text runs long, so it always stays one page."""
import io
import pathlib
import unicodedata
from datetime import datetime

from reportlab.lib.colors import HexColor
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (Frame, KeepInFrame, Paragraph, Spacer, Table, TableStyle)
from xml.sax.saxutils import escape

from . import kb

FONTS = pathlib.Path(__file__).resolve().parent.parent / "assets" / "fonts"
INK, PAPER, GREEN, AMBER, MUTED, LINE = (HexColor(c) for c in ("#0C1A14", "#F4F1EA", "#1F6F4A", "#C08A14", "#55605A", "#D8D2C4"))
_REGISTERED = False
_CMAP = set()


def _fonts():
    global _REGISTERED, _CMAP
    if _REGISTERED:
        return
    for name, file in [("RM-Display", "ChakraPetch-Bold.ttf"), ("RM-Display-Semi", "ChakraPetch-SemiBold.ttf"),
                       ("RM-Mono", "IBMPlexMono-Regular.ttf"), ("RM-Mono-Bold", "IBMPlexMono-SemiBold.ttf"),
                       ("RM-Mono-Italic", "IBMPlexMono-Italic.ttf")]:
        pdfmetrics.registerFont(TTFont(name, str(FONTS / file)))
    pdfmetrics.registerFontFamily("RM-Mono", normal="RM-Mono", bold="RM-Mono-Bold", italic="RM-Mono-Italic",
                                  boldItalic="RM-Mono-Bold")
    _CMAP = set(pdfmetrics.getFont("RM-Mono").face.charToGlyph)
    _REGISTERED = True


SPECIAL = {"β": "beta", "−": "-", "→": "->", "≥": ">=", "≤": "<="}


def _t(text: str) -> str:
    """Escapes for reportlab and replaces characters the brand font does not contain (e.g. ć becomes c)."""
    out = []
    for ch in str(text or ""):
        if ord(ch) in _CMAP or ch in "\n":
            out.append(ch)
        elif ch in SPECIAL:
            out.append(SPECIAL[ch])
        else:
            base = unicodedata.normalize("NFKD", ch).encode("ascii", "ignore").decode()
            out.append(base or "?")
    return escape("".join(out))


def _styles():
    s = {
        "kicker": ParagraphStyle("k", fontName="RM-Display-Semi", fontSize=7.5, leading=9, textColor=GREEN),
        "h1": ParagraphStyle("h1", fontName="RM-Display", fontSize=17, leading=19.5, textColor=INK, spaceAfter=4),
        "lead": ParagraphStyle("lead", fontName="RM-Mono", fontSize=8.6, leading=12, textColor=INK, spaceAfter=6),
        "h2": ParagraphStyle("h2", fontName="RM-Display", fontSize=9, leading=11, textColor=INK, spaceBefore=6, spaceAfter=3),
        "cell": ParagraphStyle("c", fontName="RM-Mono", fontSize=7.4, leading=9.6, textColor=INK, alignment=TA_LEFT),
        "cellb": ParagraphStyle("cb", fontName="RM-Display-Semi", fontSize=8, leading=9.6, textColor=INK),
        "small": ParagraphStyle("s", fontName="RM-Mono", fontSize=6.3, leading=8, textColor=MUTED),
        "box": ParagraphStyle("b", fontName="RM-Mono", fontSize=8, leading=11, textColor=INK),
    }
    return s


def _table(rows, widths, header=True, bg=None):
    t = Table(rows, colWidths=widths)
    style = [("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 4),
             ("RIGHTPADDING", (0, 0), (-1, -1), 4), ("TOPPADDING", (0, 0), (-1, -1), 3),
             ("BOTTOMPADDING", (0, 0), (-1, -1), 3), ("LINEBELOW", (0, 0), (-1, -1), 0.4, LINE)]
    if header:
        style += [("BACKGROUND", (0, 0), (-1, 0), INK), ("LINEBELOW", (0, 0), (-1, 0), 0, INK)]
    if bg:
        style += [("BACKGROUND", (0, 1 if header else 0), (-1, -1), bg)]
    t.setStyle(TableStyle(style))
    return t


def build_pdf(b: dict, title: str, topics: list, sources: list) -> bytes:
    _fonts()
    st = _styles()
    head = ParagraphStyle("hd", parent=st["cellb"], textColor=PAPER, fontSize=7.2)
    W, H = A4
    margin = 14 * mm
    width = W - 2 * margin
    story = [
        Paragraph(_t(f"{', '.join(topics) or 'All topics'}  ·  {len(sources)} peer reviewed studies").upper(), st["kicker"]),
        Spacer(1, 3), Paragraph(_t(b["headline"]), st["h1"]), Paragraph(_t(b["lead"]), st["lead"]),
    ]
    if b.get("sections"):
        rows = [[Paragraph("MECHANISM", head), Paragraph("WHAT THE STUDY FOUND", head), Paragraph("FOR MARKETING PRACTICE (HYPOTHESIS)", head)]]
        for s in b["sections"]:
            a = kb.by_id().get(s["id"])
            src = f"<br/><font name='RM-Mono' size='6.2' color='#55605A'>{_t(kb.intext(a)) if a else ''}</font>"
            rows.append([Paragraph(_t(s["mechanism"]).upper() + src, st["cellb"]),
                         Paragraph(_t(f"{s['what']} {s.get('why', '')}"), st["cell"]),
                         Paragraph(_t(s.get("impl") or s.get("rewe") or ""), st["cell"])])
        story += [Paragraph("FINDINGS", st["h2"]), _table(rows, [0.2 * width, 0.48 * width, 0.32 * width])]
    if b.get("bullets"):
        rows = [[Paragraph(_t(f"{x['text']} ({kb.intext(kb.by_id()[x['id']])})"), st["cell"])] for x in b["bullets"]]
        story += [Paragraph("FINDINGS", st["h2"]), _table(rows, [width], header=False)]
    if b.get("takeaway"):
        box = Table([[Paragraph("<font name='RM-Display-Semi' color='#1F6F4A'>BOTTOM LINE · HYPOTHESIS</font><br/>"
                                + _t(b["takeaway"]), st["box"])]], colWidths=[width])
        box.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), HexColor("#E7EFE9")), ("LEFTPADDING", (0, 0), (-1, -1), 7),
                                 ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))
        story += [Spacer(1, 7), box]
    if b.get("options"):
        rows = [[Paragraph(x, head) for x in ("OPTION TO TEST", "WHAT WE WOULD DO", "EFFORT", "OWNER", "KPI")]]
        for i, o in enumerate(b["options"]):
            rows.append([Paragraph(_t(f"{chr(65 + i)}  {o['title']}"), st["cellb"]), Paragraph(_t(o["action"]), st["cell"]),
                         Paragraph(_t(o["effort"]).upper(), st["cell"]), Paragraph(_t(o["owner"]), st["cell"]),
                         Paragraph(_t(o["measure"]), st["cell"])])
        story += [Paragraph("PUT IT INTO PRACTICE", st["h2"]),
                  _table(rows, [0.2 * width, 0.37 * width, 0.1 * width, 0.15 * width, 0.18 * width])]
        decide = []
        if b.get("start_with"):
            decide.append(f"<font name='RM-Display-Semi'>START WITH</font>  {_t(b['start_with'])}")
        if b.get("decide_by"):
            decide.append(f"<font name='RM-Display-Semi'>HOW TO DECIDE</font>  {_t(b['decide_by'])}")
        if decide:
            story += [Spacer(1, 4), Paragraph("<br/>".join(decide), st["cell"])]
    if b.get("questions"):
        q = "<br/>".join(f"{i}.  {_t(x)}" for i, x in enumerate(b["questions"], 1))
        box = Table([[Paragraph("<font name='RM-Display-Semi' color='#8A5A00'>QUESTIONS FOR THE MEETING</font><br/>" + q,
                                st["box"])]], colWidths=[width])
        box.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 0.9, AMBER), ("BACKGROUND", (0, 0), (-1, -1), HexColor("#FFF6E3")),
                                 ("LEFTPADDING", (0, 0), (-1, -1), 7), ("TOPPADDING", (0, 0), (-1, -1), 5),
                                 ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))
        story += [Spacer(1, 7), box]
    if b.get("caveat"):
        story += [Spacer(1, 5), Paragraph("<i>Keep in mind: " + _t(b["caveat"]) + "</i>", st["cell"])]
    story += [Spacer(1, 6), Paragraph("REFERENCES (APA 7)", ParagraphStyle("r", parent=st["small"], fontName="RM-Mono-Bold")),
              *[Paragraph(_t(s["apa"]), st["small"]) for s in sources]]

    buf = io.BytesIO()
    from reportlab.pdfgen import canvas

    c = canvas.Canvas(buf, pagesize=A4)
    c.setTitle(f"RetailMind AI · {title}")
    c.setFillColor(INK)
    c.rect(0, H - 22 * mm, W, 22 * mm, stroke=0, fill=1)
    c.setFillColor(PAPER)
    c.setFont("RM-Display", 11)
    c.drawString(margin, H - 11 * mm, "RETAILMIND AI")
    c.setFillColor(HexColor("#E0A526"))
    c.setFont("RM-Display-Semi", 7.5)
    c.drawString(margin, H - 16.5 * mm, "MEETING ONE-PAGER")
    c.setFillColor(PAPER)
    c.setFont("RM-Mono", 7.5)
    c.drawRightString(W - margin, H - 11 * mm, _t(title)[:90].replace("&amp;", "&"))
    c.drawRightString(W - margin, H - 16.5 * mm, datetime.now().strftime("%d.%m.%Y"))
    c.setFillColor(MUTED)
    c.setFont("RM-Mono", 6)
    c.drawString(margin, 8 * mm, "Written by AI (Claude) from the listed peer reviewed studies. Check before you act on it. "
                                 "Student prototype, CBS International Business School.")
    frame = Frame(margin, 13 * mm, width, H - 22 * mm - 19 * mm, leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
    frame.addFromList([KeepInFrame(width, H - 41 * mm, story, mode="shrink")], c)
    c.showPage()
    c.save()
    return buf.getvalue()
