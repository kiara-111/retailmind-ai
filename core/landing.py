"""Landing page shown before the access code is entered. Pure HTML and CSS (no script), rendered with st.html.
Fonts are self hosted under /app/static/fonts (SIL Open Font License), so no visitor data goes to a font service."""
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
MARK_DARK = (ROOT / "assets" / "mark_on_dark.svg").read_text()

INK, PAPER, GREEN, MINT, AMBER = "#0C1A14", "#F1EEE6", "#1F6F4A", "#5BC08C", "#E0A526"

CSS = f"""<style>
@font-face{{font-family:"RM Display";src:url(/app/static/fonts/chakra-petch-latin-600-normal.woff2) format("woff2");font-weight:600;font-display:swap}}
@font-face{{font-family:"RM Display";src:url(/app/static/fonts/chakra-petch-latin-700-normal.woff2) format("woff2");font-weight:700;font-display:swap}}
@font-face{{font-family:"RM Mono";src:url(/app/static/fonts/ibm-plex-mono-latin-400-normal.woff2) format("woff2");font-weight:400;font-display:swap}}
@font-face{{font-family:"RM Mono";src:url(/app/static/fonts/ibm-plex-mono-latin-600-normal.woff2) format("woff2");font-weight:600;font-display:swap}}
[data-testid="stHeader"]{{display:none}}
[data-testid="stElementContainer"]:has(style){{display:none}}
.block-container [data-testid="stVerticalBlock"]{{gap:0}}
.st-key-rm_top [data-testid="stVerticalBlock"],.st-key-rm_top [data-testid="stHorizontalBlock"]{{gap:.8rem}}
.stApp{{background:{INK};color:{PAPER}}}
.stApp::before{{content:"";position:fixed;inset:0;pointer-events:none;z-index:0;opacity:.07;
  background-image:url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='160' height='160'><filter id='n'><feTurbulence type='fractalNoise' baseFrequency='.9' numOctaves='2'/></filter><rect width='100%' height='100%' filter='url(%23n)'/></svg>")}}
.block-container{{max-width:100%!important;padding:0 0 3rem!important}}
.rm-wrap{{max-width:1240px;margin:0 auto;padding:0 2.2rem}}
.rm-d{{font-family:"RM Display","Segoe UI",sans-serif;text-transform:uppercase;letter-spacing:.02em}}
.rm-m,.rm-land p,.rm-land li{{font-family:"RM Mono",ui-monospace,Menlo,monospace}}

/* top bar (Streamlit container with key rm_top) */
[data-testid="stLayoutWrapper"]:has(> .st-key-rm_top){{position:sticky;top:0;z-index:50}}
.st-key-rm_top{{padding:.7rem max(2.2rem,calc((100% - 1240px)/2 + 2.2rem)) .6rem;
  background:rgba(12,26,20,.78);backdrop-filter:blur(10px);-webkit-backdrop-filter:blur(10px);border-bottom:1px solid rgba(241,238,230,.08)}}
.rm-brand{{display:flex;align-items:center;gap:.6rem;font:700 1.25rem "RM Display",sans-serif;letter-spacing:.05em;color:{PAPER};white-space:nowrap}}
.rm-brand svg{{width:34px;height:34px}}.rm-brand b{{color:{MINT};font-weight:700}}
.rm-nav{{font:500 .78rem "RM Mono",monospace;letter-spacing:.06em;text-transform:uppercase;white-space:nowrap;text-align:right}}
.rm-nav a{{color:{PAPER}!important;text-decoration:none;opacity:.85}}.rm-nav a:hover{{opacity:1;color:{AMBER}!important}}
.rm-nav span{{opacity:.35;margin:0 .45rem}}
.st-key-rm_top [data-testid="stForm"]{{border:none;padding:0}}
.st-key-rm_top [data-testid="stTextInputRootElement"]{{background:rgba(241,238,230,.07)!important;border:1px solid rgba(241,238,230,.28)!important;border-radius:0!important}}
.st-key-rm_top [data-testid="stTextInputRootElement"] *{{background:transparent!important;border-radius:0!important}}
.st-key-rm_top input{{font-family:"RM Mono",monospace!important;color:{PAPER}!important;letter-spacing:.08em;caret-color:{AMBER}}}
.st-key-rm_top [data-testid="stTextInputRootElement"] button{{color:rgba(241,238,230,.7)!important}}
.st-key-rm_top input::placeholder{{color:rgba(241,238,230,.55)!important;text-transform:uppercase}}
.st-key-rm_top .stButton button,.st-key-rm_top [data-testid="stFormSubmitButton"] button{{font-family:"RM Display",sans-serif!important;text-transform:uppercase;letter-spacing:.06em;font-weight:700;
  background:{AMBER}!important;color:{INK}!important;border:none!important;border-radius:0!important;
  clip-path:polygon(0 0,calc(100% - 10px) 0,100% 10px,100% 100%,0 100%)}}
.st-key-rm_top .stButton button p,.st-key-rm_top [data-testid="stFormSubmitButton"] button p{{font-weight:700!important;color:{INK}!important}}
[data-testid="stDialog"] *{{color:inherit}}
[data-testid="stDialog"] [role="dialog"]{{background:{INK};color:{PAPER};border:1px solid rgba(241,238,230,.18);border-radius:0}}
[data-testid="stDialog"] input{{color:{PAPER}!important;font-family:"RM Mono",monospace!important}}
[data-testid="stDialog"] [data-testid="stTextInputRootElement"]{{background:rgba(241,238,230,.07)!important;border-radius:0!important}}
[data-testid="stDialog"] [data-testid="stTextInputRootElement"] *{{background:transparent!important}}
[data-testid="stDialog"] [data-testid="stFormSubmitButton"] button{{background:{AMBER}!important;color:{INK}!important;border:none!important;
  border-radius:0!important;font-family:"RM Display",sans-serif!important;text-transform:uppercase;letter-spacing:.06em}}
[data-testid="stDialog"] [data-testid="stFormSubmitButton"] button p{{color:{INK}!important;font-weight:700!important}}
[data-testid="stDialog"] p,[data-testid="stDialog"] li{{font-family:"RM Mono",monospace}}
[data-testid="stDialog"] h2,[data-testid="stDialog"] [data-testid="stHeading"] *{{font-family:"RM Display",sans-serif!important;text-transform:uppercase}}
.st-key-rm_top [data-testid="stAlert"]{{padding:.2rem .6rem}}

/* hero */
.rm-hero{{position:relative;height:min(78vh,700px);min-height:560px;overflow:hidden;
  background:radial-gradient(ellipse 52% 95% at 86% 62%,{PAPER} 0 38%,#E6DBBD 47%,#8DB197 58%,#2A5E45 71%,{INK} 88%)}}
.rm-hero .rm-wrap{{position:relative;height:100%}}
.rm-hero::after{{content:"";position:absolute;inset:0;pointer-events:none;
  background-image:linear-gradient(rgba(241,238,230,.06) 1px,transparent 1px),linear-gradient(90deg,rgba(241,238,230,.06) 1px,transparent 1px);
  background-size:90px 90px;mask-image:linear-gradient(90deg,#000 0 45%,transparent 70%)}}
.rm-mark{{position:absolute;left:40%;top:9%;width:290px;height:290px;transform:translateX(-50%);
  filter:drop-shadow(0 30px 40px rgba(12,26,20,.55));animation:rmfloat 7s ease-in-out infinite}}
.rm-mark svg{{width:100%;height:100%}}
@keyframes rmfloat{{0%,100%{{transform:translate(-50%,0) rotate(-2deg)}}50%{{transform:translate(-50%,-14px) rotate(2deg)}}}}
.rm-tok{{position:absolute;font:500 .78rem "RM Mono",monospace;color:rgba(241,238,230,.55);letter-spacing:.05em}}
.rm-tok.dark{{color:rgba(12,26,20,.45)}}
.rm-hero-bottom{{position:absolute;left:2.2rem;right:2.2rem;bottom:48px;display:grid;grid-template-columns:1.15fr 1fr;gap:3rem;align-items:end;z-index:2}}
.rm-chip{{display:inline-flex;align-items:center;gap:.5rem;font:600 .82rem "RM Display",sans-serif;letter-spacing:.08em;text-transform:uppercase}}
.rm-chip span{{background:{PAPER};color:{INK};padding:.2rem .6rem}}
.rm-chip i{{display:inline-block;width:4px;height:1.35rem;background:{PAPER};box-shadow:8px 0 0 {PAPER};margin-right:8px}}
.rm-h1{{font:700 clamp(2.6rem,6.2vw,4.9rem)/.98 "RM Display",sans-serif;text-transform:uppercase;margin:.6rem 0 0;color:{PAPER};
  word-break:keep-all;overflow-wrap:normal;hyphens:none}}
.rm-h1 .l2{{display:flex;align-items:center;gap:1rem;padding-left:3.2rem}}
.rm-h1 .l2::before{{content:"";width:2.4rem;height:3px;background:{PAPER};opacity:.8}}
.rm-hero-text{{color:{INK};font-size:.92rem;line-height:1.65;max-width:30rem;margin:0 0 0 auto}}

/* sections */
.rm-sec{{padding:5.5rem 0 1rem;scroll-margin-top:80px}}
.rm-h2{{font:700 clamp(2rem,4.4vw,3.4rem)/1 "RM Display",sans-serif;text-transform:uppercase;margin:.7rem 0 2.4rem;color:{PAPER}}}
.rm-h2 .l2{{display:flex;align-items:center;gap:1rem;padding-left:2.6rem}}
.rm-h2 .l2::before{{content:"";width:2rem;height:3px;background:{PAPER};opacity:.8}}
.rm-grid{{display:grid;gap:1.2rem}}.rm-g3{{grid-template-columns:repeat(3,1fr)}}.rm-g4{{grid-template-columns:repeat(4,1fr)}}
.rm-call{{position:relative;padding:.4rem 0 .4rem 1.3rem;border-left:1.5px solid rgba(241,238,230,.6)}}
.rm-call::before,.rm-call::after{{content:"";position:absolute;left:-1px;width:10px;height:1.5px;background:rgba(241,238,230,.6)}}
.rm-call::before{{top:0}}.rm-call::after{{bottom:0}}
.rm-call h4,.rm-card h4{{font:600 1.05rem "RM Display",sans-serif;text-transform:uppercase;letter-spacing:.04em;margin:0 0 .5rem;color:{PAPER};
  display:flex;align-items:center;gap:.55rem}}
.rm-call h4::before{{content:"";width:10px;height:10px;border:1.5px solid {AMBER};flex:none}}
.rm-call p,.rm-card p,.rm-step p{{font-size:.86rem;line-height:1.65;color:rgba(241,238,230,.78);margin:0}}
.rm-step{{border-top:1px solid rgba(241,238,230,.18);padding-top:1rem}}
.rm-step .n{{font:700 2.6rem "RM Display",sans-serif;color:{MINT};line-height:1}}
.rm-step h4{{font:600 1.15rem "RM Display",sans-serif;text-transform:uppercase;letter-spacing:.05em;margin:.6rem 0 .4rem;color:{PAPER}}}
.rm-card{{background:rgba(241,238,230,.04);border:1px solid rgba(241,238,230,.14);padding:1.3rem 1.2rem 1.4rem;
  clip-path:polygon(0 0,calc(100% - 16px) 0,100% 16px,100% 100%,0 100%)}}
.rm-card .tag{{font:500 .72rem "RM Mono",monospace;color:{AMBER};letter-spacing:.06em;text-transform:uppercase;display:block;margin-bottom:.8rem}}
.rm-card.main{{background:rgba(91,192,140,.10);border-color:rgba(91,192,140,.45)}}
.rm-foot{{margin-top:5rem;padding-top:1.4rem;border-top:1px solid rgba(241,238,230,.14);display:flex;justify-content:space-between;gap:2rem;
  font:400 .75rem/1.6 "RM Mono",monospace;color:rgba(241,238,230,.6)}}
.rm-foot .rm-brand{{font-size:1rem}}.rm-foot .rm-brand svg{{width:26px;height:26px}}
@media (max-width:900px){{
  .rm-hero{{height:auto;min-height:0;padding-bottom:2rem;background:radial-gradient(ellipse 120% 55% at 50% 22%,#4F8A6A 0 14%,#2A5E45 38%,#173A2A 58%,{INK} 82%)}}
  .rm-mark{{position:relative;left:auto;top:auto;transform:none;margin:2.2rem auto 1rem;width:190px;height:190px;animation:none}}
  .rm-hero-bottom{{position:relative;left:auto;right:auto;bottom:auto;grid-template-columns:1fr;gap:1.4rem;padding:0}}
  .rm-hero-text{{background:{PAPER};padding:1rem 1.1rem}}
  .rm-h1{{font-size:2.5rem}}.rm-h1 .l2{{padding-left:1.2rem;gap:.6rem}}.rm-h1 .l2::before{{width:1.2rem}}
  .rm-h2{{font-size:1.9rem}}.rm-h2 .l2{{padding-left:1.2rem}}[data-testid="stLayoutWrapper"]:has(> .st-key-rm_top){{position:relative}}
  .rm-tok{{display:none}}.rm-g3,.rm-g4{{grid-template-columns:1fr}}.rm-nav{{display:none}}.rm-foot{{flex-direction:column}}}}
@media (prefers-reduced-motion:reduce){{.rm-mark{{animation:none}}}}
/* scroll driven motion (CSS only). Browsers without support simply show everything static. */
[data-testid="stMain"]{{scroll-behavior:smooth}}
@media (prefers-reduced-motion:no-preference){{
@supports (animation-timeline:view()){{
  @keyframes rmRise{{from{{opacity:0;translate:0 60px}}to{{opacity:1;translate:0 0}}}}
  @keyframes rmLine{{from{{scale:0 1}}to{{scale:1 1}}}}
  @keyframes rmMarkOut{{to{{translate:-40% -120px;scale:.55;rotate:-14deg;opacity:.15}}}}
  @keyframes rmL1Out{{to{{translate:-90px 0;opacity:.2}}}}
  @keyframes rmL2Out{{to{{translate:120px 0;opacity:.2}}}}
  @keyframes rmFadeOut{{to{{opacity:0;translate:0 -40px}}}}
  @keyframes rmDim{{to{{opacity:1}}}}
  @keyframes rmBar{{to{{background:rgba(12,26,20,.94);border-bottom-color:rgba(91,192,140,.35)}}}}
  @keyframes rmTok{{to{{translate:0 -160px;opacity:0}}}}
  .rm-hero::before{{content:"";position:absolute;inset:0;z-index:1;pointer-events:none;background:{INK};opacity:0;
    animation:rmDim linear both;animation-timeline:scroll(nearest);animation-range:0px 85vh}}
  .rm-mark{{animation:rmfloat 7s ease-in-out infinite,rmMarkOut linear both;animation-timeline:auto,scroll(nearest);animation-range:normal,0px 80vh}}
  .rm-h1 .l1{{display:block;animation:rmL1Out linear both;animation-timeline:scroll(nearest);animation-range:40px 70vh}}
  .rm-h1 .l2{{animation:rmL2Out linear both;animation-timeline:scroll(nearest);animation-range:40px 70vh}}
  .rm-hero-text,.rm-hero .rm-chip{{animation:rmFadeOut linear both;animation-timeline:scroll(nearest);animation-range:0px 55vh}}
  .rm-tok{{animation:rmTok linear both;animation-timeline:scroll(nearest);animation-range:0px 80vh}}
  /* the hero stays pinned and the sections slide over it like a curtain */
  @media (min-width:901px){{
    [data-testid="stElementContainer"]:has(.rm-hero){{position:sticky;top:62px;z-index:0}}
    [data-testid="stElementContainer"]:has(.rm-sec){{position:relative;z-index:2;background:{INK};
      box-shadow:0 -40px 60px rgba(12,26,20,.9);border-top:1px solid rgba(241,238,230,.08)}}
  }}
  .rm-sec .rm-chip,.rm-h2,.rm-call,.rm-step,.rm-card{{animation:rmRise linear both;animation-timeline:view();animation-range:entry 5% cover 28%}}
  .rm-g3>:nth-child(2),.rm-g4>:nth-child(2){{animation-range:entry 15% cover 33%}}
  .rm-g3>:nth-child(3),.rm-g4>:nth-child(3){{animation-range:entry 25% cover 38%}}
  .rm-g4>:nth-child(4){{animation-range:entry 35% cover 43%}}
  .rm-h2 .l2::before,.rm-step{{transform-origin:left}}
  .rm-h2 .l2::before{{animation:rmLine linear both;animation-timeline:view();animation-range:entry 30% cover 40%}}
  [data-testid="stLayoutWrapper"]:has(> .st-key-rm_top){{scroll-timeline:none}}
  .st-key-rm_top{{animation:rmBar linear both;animation-timeline:scroll(nearest);animation-range:0px 160px}}
}}}}
@media (max-width:900px){{.rm-mark{{animation:none!important}}}}
</style>"""


def brand(size_class: str = "") -> str:
    return f'<div class="rm-brand {size_class}">{MARK_DARK}<span>RETAILMIND<b> AI</b></span></div>'


NAV = ('<div class="rm-nav"><a href="#about">About</a><span>/</span><a href="#how">How it works</a>'
       '<span>/</span><a href="#who">For whom</a></div>')


def hero(n_articles: int, n_topics: int) -> str:
    toks = [("[R07]", "4%", "18%", ""), ("APA 7 · DOI", "14%", "40%", ""), (f"n = {n_articles} studies", "27%", "58%", ""),
            ("[R21]", "70%", "30%", "dark"), (f"{n_topics} topics", "88%", "14%", "dark"), ("[R34]", "58%", "6%", "")]
    tok_html = "".join(f'<span class="rm-tok {c}" style="left:{x};top:{y}">{t}</span>' for t, x, y, c in toks)
    return f"""<div class="rm-land"><section class="rm-hero" id="top"><div class="rm-wrap">{tok_html}
<div class="rm-mark" aria-hidden="true">{MARK_DARK}</div>
<div class="rm-hero-bottom"><div><div class="rm-chip"><span>Research briefings for</span><i></i></div>
<h1 class="rm-h1"><span class="l1">Marketing</span><span class="l2">leadership</span></h1></div>
<p class="rm-hero-text">Marketing teams are expected to decide on evidence, but nobody has time to read journals.
RetailMind AI turns peer reviewed studies on consumer psychology into short, sourced briefings and delivers them
automatically, when and where you want them.</p></div></div></section></div>"""


def sections(n_articles: int) -> str:
    return f"""<div class="rm-land rm-wrap">
<section class="rm-sec" id="about"><div class="rm-chip"><span>Understanding</span><i></i></div>
<h2 class="rm-h2">What is<span class="l2">RetailMind AI?</span></h2>
<div class="rm-grid rm-g3">
<div class="rm-call"><h4>Only peer reviewed evidence</h4><p>Built on {n_articles} journal articles in consumer psychology.
Every claim names its study in APA 7 with DOI, and the code removes any source that is not in the dataset.</p></div>
<div class="rm-call"><h4>Arrives on its own</h4><p>Choose topics, format, timing and channel once. Briefings reach your inbox
or Telegram while you work on other things.</p></div>
<div class="rm-call"><h4>From finding to decision</h4><p>Each briefing ends with options to test, the KPI to watch and a simple
pilot rule. Ideas for REWE are marked as hypotheses.</p></div></div></section>

<section class="rm-sec" id="how"><div class="rm-chip"><span>Process</span><i></i></div>
<h2 class="rm-h2">How it<span class="l2">works</span></h2>
<div class="rm-grid rm-g3">
<div class="rm-step"><div class="n">01</div><h4>Choose</h4><p>Pick topics such as pricing, loyalty or private labels,
then the format, the channel and when it should arrive.</p></div>
<div class="rm-step"><div class="n">02</div><h4>Read</h4><p>Claude reads only the selected studies. The code checks every
citation against the dataset before anything is sent.</p></div>
<div class="rm-step"><div class="n">03</div><h4>Decide</h4><p>You get the key message, one card per study and options to pilot,
each with effort, owner and the KPI to watch.</p></div></div></section>

<section class="rm-sec" id="who"><div class="rm-chip"><span>Built for</span><i></i></div>
<h2 class="rm-h2">Who it<span class="l2">serves</span></h2>
<div class="rm-grid rm-g4">
<div class="rm-card main"><span class="tag">Primary</span><h4>Marketing leadership</h4><p>Five minutes of evidence before the
next campaign, pricing or loyalty decision.</p></div>
<div class="rm-card"><span class="tag">Team</span><h4>Category and pricing</h4><p>Findings on promotions, assortment and price
perception, ready for the next review.</p></div>
<div class="rm-card"><span class="tag">Team</span><h4>Brand and CRM</h4><p>Research on loyalty, private labels and social media,
translated into tests.</p></div>
<div class="rm-card"><span class="tag">Transfer</span><h4>Any knowledge team</h4><p>Swap the dataset, keep the pipeline. The same
flow works for any firm that must stay current with research.</p></div></div></section>

<footer class="rm-foot"><div>{brand()}<div style="margin-top:.6rem">Sign in at the top right with your name and email to start.</div></div>
<div style="max-width:34rem">Student prototype, CBS International Business School. Not an official REWE product.
Briefings are written by AI (Claude) from the listed studies; check them before you act on them.</div></footer></div>"""


BRIEF_CSS = f"""<style>
.rm-brief-wrap{{max-width:880px;margin:2.2rem auto 3rem;padding:0 1.4rem}}
.rm-brief-meta{{font:500 .78rem "RM Mono",monospace;letter-spacing:.06em;text-transform:uppercase;color:rgba(241,238,230,.7);margin:.8rem 0 1.2rem}}
.rm-brief{{background:{PAPER};color:{INK};padding:2rem 2.2rem;clip-path:polygon(0 0,calc(100% - 22px) 0,100% 22px,100% 100%,0 100%)}}
.rm-brief h2{{font:700 1.7rem/1.15 "RM Display",sans-serif;text-transform:uppercase;margin:0 0 1rem;color:{INK}}}
.rm-brief h3{{font:600 1.05rem "RM Display",sans-serif;text-transform:uppercase;letter-spacing:.04em;margin:1.6rem 0 .5rem;color:{GREEN}}}
.rm-brief p,.rm-brief li{{font:400 .92rem/1.7 "RM Mono",monospace;color:{INK}}}
.rm-brief strong{{font-weight:600}}.rm-brief a{{color:{GREEN}}}
.rm-brief em{{color:#55605A}}
.rm-actions{{display:flex;flex-wrap:wrap;gap:.6rem;margin:1.4rem 0 0}}
.rm-actions a{{font:600 .8rem "RM Display",sans-serif;text-transform:uppercase;letter-spacing:.06em;text-decoration:none!important;
  padding:.6rem 1rem;border:1px solid rgba(241,238,230,.35);color:{PAPER}!important}}
.rm-actions a.main{{background:{AMBER};border-color:{AMBER};color:{INK}!important;clip-path:polygon(0 0,calc(100% - 9px) 0,100% 9px,100% 100%,0 100%)}}
.rm-brief-foot{{font:400 .74rem/1.6 "RM Mono",monospace;color:rgba(241,238,230,.6);margin-top:1.6rem}}
</style>"""


def briefing_page(d: dict, body_html: str, title: str, when: str, links: dict) -> str:
    acts = "".join(f'<a class="{"main" if i == 0 else ""}" href="{escape_attr(u)}" target="_blank">{label}</a>'
                   for i, (label, u) in enumerate(links.items()))
    return f"""<div class="rm-brief-wrap">{brand()}
<div class="rm-brief-meta">{title} · {when}</div>
<div class="rm-brief">{body_html}</div>
<div class="rm-actions">{acts}</div>
<div class="rm-brief-foot">Written by AI (Claude) from peer reviewed studies, see references. Check before you act on it.
Student prototype, CBS International Business School. Not an official REWE product.</div></div>"""


def escape_attr(text: str) -> str:
    return (text or "").replace("&", "&amp;").replace('"', "&quot;").replace("<", "&lt;")
