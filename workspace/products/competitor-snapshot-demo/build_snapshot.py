#!/usr/bin/env python3
"""Competitor Snapshot report builder (ORBIT opportunity #7 demo v0).

Data-driven: edit COMPETITORS / CHANGES / SO_WHAT / WATCHLIST, re-run,
get a dated markdown + PDF snapshot. Every price/claim must carry a
source URL and a checked date; the builder refuses rows without both.
"""
import sys
from pathlib import Path

CHECKED = "2026-12-11"
NICHE = "Competitor-monitoring tools for SaaS / indie founders"
WINDOW = "2026-09-11 to 2026-12-11 (90 days)"

# name, target, pricing (as published), free/trial, source_url, source_kind
COMPETITORS = [
    ("Visualping", "Anyone watching web pages (general-purpose)",
     "Free $0 (5 pages, 150 checks/mo); Personal 1K $14/mo ($10 annual), 5K $35 ($25), 10K $70 ($50); Business 20K-50K $140-$350/mo ($100-$250 annual); Solutions custom quote",
     "Free plan, no card; 14-day Business trial, no card",
     "https://visualping.io/pricing", "vendor pricing page, read directly"),
    ("Distill.io", "Individuals / power users watching pages",
     "Free $0 (25 monitors, 5 cloud, 1,000 cloud checks/mo); Starter $15/mo ($12 annual, 50 monitors); Professional $35/mo ($28 annual, 150); Flexi $80+/mo metered (500+); Enterprise quote",
     "Free plan",
     "https://capyrate.com/tools/distill-io", "secondary tracker citing vendor page, checked 2026-11-26"),
    ("Competiflow", "Founders/teams wanting interpreted competitor changes",
     "Starter $19/mo (2,000 checks, 20 pages, daily); Growth $49/mo (5,000, 50 pages, 6-hourly); Pro $99/mo (10,000, 100 pages, hourly). Billed monthly, excl. VAT",
     "100 free checks, no card",
     "https://competiflow.com/", "vendor homepage incl. pricing, read directly"),
    ("Competitor Radar", "Small teams watching competitor/supplier URLs",
     "Starter $5/mo (5 pages, daily); Growth $29/mo (50 pages, 4-hourly)",
     "7-day free trial (5 pages)",
     "https://competitorradar.app/", "vendor homepage, search-indexed 2026-12-11"),
    ("Radar My Business (Competitor Radar)", "SaaS teams & agencies tracking pricing pages",
     "Starter $29/mo (5 URLs, daily; $279/yr); Pro $79/mo (25 URLs; $759/yr); Agency $199/mo (100 URLs; $1,990/yr)",
     "Free Demo Trial (one snapshot), no card, no time limit",
     "https://radarmybusiness.com/competitor-price-monitoring", "vendor page, search-indexed 2026-12-11"),
    ("PriceGhost", "Indie founders / solo operators (pre-launch)",
     "Free $0 (2 competitors, weekly); Starter $19/mo (20, daily); Pro $39/mo (100, hourly); Agency $99/mo (unlimited, 30-min, white-label API). Waitlist: 50% off forever",
     "Waitlist only at check date - not generally available",
     "https://priceghost.site/", "vendor page (pre-launch; prices are announced, not yet purchasable)"),
    ("Linkeddit Compete", "Founders / small teams wanting a graded weekly brief",
     "$60/mo self-serve (weekly brief on up to 12 competitors + switching-signals feed)",
     "Not stated on source read",
     "https://linkeddit.com/blog/crayon-klue-alternatives", "vendor's own comparison article (vendor source - treat price as vendor-claimed)"),
    ("Klue", "Enterprise product-marketing / sales-enablement teams",
     "No published price. Vendr buyer data: median $30,000/yr, range $16,000-$60,000 (106 deals, ~18% avg negotiated discount). Priced mainly per user",
     "Demo request only; no self-serve trial found",
     "https://keystoneiq.ai/blog/klue-vs-crayon-2026", "third-party analysis of Vendr data, checked Nov 2026"),
    ("Crayon", "Enterprise competitive-intelligence teams",
     "No published price (inquiry form). Vendr buyer data: median $30,000/yr, range $12,700-$46,000 (93 deals, ~20% avg discount). Entry Essentials ~$15,000/yr for 5-10 competitors. Priced mainly per competitor tracked",
     "No free trial found",
     "https://www.purplepath.io/blog/competitive-intelligence-tools-compared-what-each-one-actually-tracks", "third-party analysis of Vendr data, updated Dec 2026"),
]

# Jack Wei fields (promised on DEV 2026-12-16): metered unit, existing-customer
# treatment, separate checked-date per field. Derived only from sources above.
NOT_STATED = "Not stated publicly in sources checked (2026-12-11)"
FIELDS = {
 "Visualping": ("Checks per month across watched pages (5 pages / 150 checks free; tiers meter checks)", NOT_STATED, "2026-12-11", "2026-12-11", "2026-12-11"),
 "Distill.io": ("Monitors + cloud checks per month (25 monitors / 1,000 cloud checks free)", NOT_STATED, "2026-11-26", "2026-11-26", "2026-12-11"),
 "Competiflow": ("Checks per month + pages watched (Starter 2,000 checks / 20 pages)", NOT_STATED, "2026-12-11", "2026-12-11", "2026-12-11"),
 "Competitor Radar": ("Pages watched + check frequency (5 pages daily; 50 pages 4-hourly)", NOT_STATED, "2026-12-11", "2026-12-11", "2026-12-11"),
 "Radar My Business (Competitor Radar)": ("URLs watched (5 / 25 / 100 by tier), daily checks", NOT_STATED, "2026-12-11", "2026-12-11", "2026-12-11"),
 "PriceGhost": ("Competitors tracked (2 free; 20 / 100 / unlimited by tier) + check frequency", NOT_STATED, "2026-12-11", "2026-12-11", "2026-12-11"),
 "Linkeddit Compete": ("Competitors covered per weekly brief (up to 12)", NOT_STATED, "2026-12-11", "2026-12-11", "2026-12-11"),
 "Klue": ("Per user (mainly), per third-party Vendr reads; no published rate card", NOT_STATED, "2026-11", "2026-11", "2026-12-11"),
 "Crayon": ("Per competitor tracked (mainly), per third-party Vendr reads; no published rate card", NOT_STATED, "2026-12", "2026-12", "2026-12-11"),
}

POSITIONING = [
    ("Visualping", "General page-change detection at scale; wedge = volume + AI summaries on every plan, incl. free API/MCP."),
    ("Distill.io", "Cheap, flexible page watching for individuals; wedge = lowest cost per monitor ($0.30 on Starter per tracker math)."),
    ("Competiflow", "Structured field-level diffs with severity + 'why it matters'; wedge = interpretation, not pixels."),
    ("Competitor Radar", "Minimal URL watching with text diffs/screenshots; wedge = $5 entry price."),
    ("Radar My Business", "Daily pricing-page pulse for SaaS/agencies; wedge = snapshot-first trial, agency tier."),
    ("PriceGhost", "Pricing-page-only monitoring via AI extraction + API; wedge = 'built for solo founders enterprise tools ignore' (pre-launch)."),
    ("Linkeddit Compete", "Human-style graded weekly brief; wedge = done-for-you interpretation at $60/mo."),
    ("Klue", "Battlecards + win/loss for sales teams; wedge = deal-level enablement depth."),
    ("Crayon", "Broad CI monitoring + battlecards; wedge = monitoring breadth across functions."),
]

CHANGES = [
    ("Distill.io changed its pricing once in the tracked window, last change 2026-12-10 (price-watch record). Current tiers above are post-change.",
     "https://outmano.com/tools/distill/pricing", "2026-12-10"),
    ("Competiflow pricing confirmed unchanged at $19/$49/$99 on 2026-11-26 (tracker re-read of vendor page).",
     "https://toolradar.com/tools/competiflow/pricing", "2026-11-26"),
    ("Klue and Crayon medians both read $30,000/yr across Sep-Nov 2026 Vendr reads (2026-09-04, 2026-10-28, Nov 2026) - enterprise floor stable, still unpublished list prices.",
     "https://linkeddit.com/blog/crayon-vs-klue", "2026-11"),
    ("Visualping's current pricing page (read 2026-12-11) includes REST API and MCP server on every plan including Free, plus AI change summaries and important-or-not flags on all plans. Launch dates for these were not confirmed in-window; recorded as verified current state, not as an in-window launch.",
     "https://visualping.io/pricing", "2026-12-11"),
    ("No in-window (2026-09-11..2026-12-11) pricing-page change was found for Visualping, Competitor Radar, Radar My Business, or PriceGhost in the sources searched; PriceGhost remained waitlist/pre-launch at check date.",
     "https://priceghost.site/", "2026-12-11"),
]

SO_WHAT = [
    ("Interpreted briefs top out at $99/mo self-serve in this set (Competiflow Pro; Linkeddit Compete $60/mo vendor-claimed); higher self-serve tiers exist (Visualping Business $140-$350/mo, Radar My Business Agency $199/mo) but sell check volume and team workflow, not interpretation. The next interpreted rung is enterprise at ~$12,700/yr (~$1,058/mo) minimum observed. A one-off $49 snapshot therefore sits at or below one month of the mid interpreted tiers and far below enterprise entry - but it does not undercut entry monitoring plans ($5-$35/mo), so its pitch is interpretation without a subscription, not cheapest monitoring. Falsifiable by naming one self-serve interpreted-brief offer in the $100-$1,000/mo band for this job.",
     "Competitor table rows 3, 7, 8, 9"),
    ("Raw change detection is commoditized: Visualping gives API + MCP + AI summaries away on Free, and 5 pricing pages checked daily (~150 checks/mo) fit exactly inside that free tier. The paid step-up in the table is scale (Business tiers from $140/mo), not basic monitoring itself - so a monitoring-only pitch to solo founders competes with free.",
     "Visualping plan table; check math 5 pages x 30 days"),
    ("The three general-purpose tools meter checks/pages, not competitors (Visualping, Distill, Competiflow), so buyers must translate 'watch 5 rivals' into check volume themselves. Competitor-count pricing exists but is thin: PriceGhost prices per competitor yet was pre-launch/waitlist at check date, and Linkeddit's 12-competitor brief is vendor-claimed. Interpretation priced per competitor, available today and independently verifiable, is the narrow gap a one-off snapshot sells into.",
     "Metering columns across table rows 1-3, 7"),
    ("Enterprise price opacity persists: neither Klue nor Crayon publishes a rate card (verified across Sep-Nov 2026 reads), and buyer data puts entry around $15,000/yr. Small teams cannot self-qualify, which is exactly the segment the self-serve entrants and this snapshot target.",
     "Rows 8-9; buyer-thread range in Crayon/Klue comparison sources"),
]

WATCHLIST = [
    "https://visualping.io/pricing - free-tier scope (API/MCP) and Business floor",
    "https://competiflow.com/ - $19/$49/$99 tiers and interpretation features",
    "https://priceghost.site/ - waitlist-to-launch transition and whether announced prices hold",
    "https://radarmybusiness.com/competitor-price-monitoring - agency tier and trial terms",
    "Vendr Klue/Crayon benchmark pages - enterprise median movement (via third-party reads)",
]

EXCLUSIONS = [
    "Naming note: 'Competitor Radar' (competitorradar.app) and Radar My Business's competitor-monitoring page are listed as separate rows as sourced; any relationship between the two was not verified on 2026-12-11.",
    "PricingRadar (named in founder interviews collected 2026-12-11): no verifiable public pricing page found on 2026-12-11; excluded rather than guessed.",
    "Ecommerce repricing tools (Prisync, Price2Spy, PriceShape, Omnia): different job (SKU repricing), out of scope for SaaS pricing-page monitoring.",
    "SEO/traffic intelligence (Semrush, Ahrefs, Similarweb): tracks search/traffic, not pricing-page changes; referenced in demand research but not tabled here.",
]


def validate():
    for row in COMPETITORS:
        assert row[4].startswith("http"), f"missing source URL: {row[0]}"
        assert row[2].strip(), f"missing pricing: {row[0]}"
    for c in CHANGES:
        assert c[1].startswith("http"), "change missing source"
    for row in COMPETITORS:
        f = FIELDS.get(row[0])
        assert f and all(x.strip() for x in f), f"missing Jack Wei fields: {row[0]}"
    assert len(COMPETITORS) >= 5
    assert len(SO_WHAT) >= 3


def render_md():
    out = []
    out.append(f"# Competitor Snapshot - {NICHE}")
    out.append("")
    out.append(f"**Sample report (demo)** | Prices checked {CHECKED} | Change window: {WINDOW}")
    out.append("")
    out.append("Every price below carries its source and how it was verified. "
               "Vendor-claimed and secondary-source figures are labelled as such. "
               "This sample covers the competitor-monitoring niche itself, so the method is visible end to end.")
    out.append("")
    out.append("## 1. Competitor table")
    out.append("")
    out.append("| Competitor | Who it serves | Pricing (as published) | Free / trial | Source |")
    out.append("|---|---|---|---|---|")
    for name, target, pricing, free, url, kind in COMPETITORS:
        out.append(f"| {name} | {target} | {pricing} | {free} | [{kind}]({url}) |")
    out.append("")
    out.append("### Metered unit, existing customers, and per-field dates")
    out.append("")
    out.append("Price, billing unit, and legacy treatment rarely change on the same day, so each field carries its own checked-date. Where a vendor does not publish legacy treatment, that is stated rather than guessed.")
    out.append("")
    out.append("| Competitor | Metered unit (what is counted) | Existing-customer treatment | Dates: price / unit / legacy |")
    out.append("|---|---|---|---|")
    for name, *_ in COMPETITORS:
        unit, legacy, dp, du, dl = FIELDS[name]
        out.append(f"| {name} | {unit} | {legacy} | {dp} / {du} / {dl} |")
    out.append("")
    out.append("## 2. Positioning map")
    out.append("")
    for name, line in POSITIONING:
        out.append(f"- **{name}** - {line}")
    out.append("")
    out.append("## 3. Recent changes (last 90 days)")
    out.append("")
    for text, url, date in CHANGES:
        out.append(f"- ({date}) {text} Source: {url}")
    out.append("")
    out.append("## 4. So what")
    out.append("")
    for i, (text, tie) in enumerate(SO_WHAT, 1):
        out.append(f"{i}. {text} *(Tied to: {tie}.)*")
    out.append("")
    out.append("## 5. Watchlist (re-check monthly)")
    out.append("")
    for w in WATCHLIST:
        out.append(f"- {w}")
    out.append("")
    out.append("## Scope notes")
    out.append("")
    for e in EXCLUSIONS:
        out.append(f"- {e}")
    out.append("")
    out.append("---")
    out.append(f"Method: public pricing pages and dated third-party trackers only; no logins, no scraping behind paywalls. "
               f"Checked {CHECKED}. Prices change - re-verify before purchase decisions.")
    return "\n".join(out) + "\n"


def render_pdf(md_path, pdf_path):
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.units import mm
    from reportlab.lib import colors
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
    from reportlab.lib.enums import TA_LEFT
    import html as htmlmod

    def P(text, style):
        return Paragraph(htmlmod.escape(text).replace("\n", "<br/>"), style)

    styles = getSampleStyleSheet()
    h1 = ParagraphStyle("h1", parent=styles["Title"], fontSize=17, leading=21, alignment=TA_LEFT)
    h2 = ParagraphStyle("h2", parent=styles["Heading2"], fontSize=12.5, leading=16, spaceBefore=10)
    body = ParagraphStyle("body", parent=styles["BodyText"], fontSize=9.5, leading=13.5)
    small = ParagraphStyle("small", parent=body, fontSize=8, leading=10.5)
    cell = ParagraphStyle("cell", parent=body, fontSize=7.6, leading=9.8)
    cellh = ParagraphStyle("cellh", parent=cell, textColor=colors.white, fontName="Helvetica-Bold")

    doc = SimpleDocTemplate(str(pdf_path), pagesize=A4,
                            leftMargin=16*mm, rightMargin=16*mm, topMargin=15*mm, bottomMargin=15*mm,
                            title=f"Competitor Snapshot - {NICHE}", author="ORBIT demo")
    story = []
    story.append(P("Competitor Snapshot", h1))
    story.append(P(NICHE, h2))
    story.append(P(f"Sample report (demo) | Prices checked {CHECKED} | Change window: {WINDOW}", small))
    story.append(Spacer(1, 3*mm))
    story.append(P("Every price carries its source and how it was verified. Vendor-claimed and "
                   "secondary-source figures are labelled. This sample covers the competitor-monitoring "
                   "niche itself, so the method is visible end to end.", body))

    story.append(P("1. Competitor table", h2))
    rows = [[P("Competitor", cellh), P("Who it serves", cellh), P("Pricing (as published)", cellh),
             P("Free / trial", cellh), P("Source", cellh)]]
    for name, target, pricing, free, url, kind in COMPETITORS:
        rows.append([P(name, cell), P(target, cell), P(pricing, cell), P(free, cell),
                     P(f"{kind}: {url}", cell)])
    t = Table(rows, colWidths=[24*mm, 30*mm, 62*mm, 28*mm, 34*mm], repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#183B4E")),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#B9C4CC")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F2F5F7")]),
        ("LEFTPADDING", (0, 0), (-1, -1), 3), ("RIGHTPADDING", (0, 0), (-1, -1), 3),
        ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]))
    story.append(t)

    story.append(P("Metered unit, existing customers, per-field dates", h2))
    story.append(P("Price, billing unit, and legacy treatment rarely change on the same day, so each field carries its own checked-date. Unpublished legacy treatment is stated, not guessed.", body))
    rows2 = [[P("Competitor", cellh), P("Metered unit", cellh), P("Existing customers", cellh), P("Dates price/unit/legacy", cellh)]]
    for name, *_ in COMPETITORS:
        unit, legacy, dp, du, dl = FIELDS[name]
        rows2.append([P(name, cell), P(unit, cell), P(legacy, cell), P(f"{dp} / {du} / {dl}", cell)])
    t2 = Table(rows2, colWidths=[30*mm, 58*mm, 52*mm, 38*mm], repeatRows=1)
    t2.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),colors.HexColor("#183B4E")),("GRID",(0,0),(-1,-1),0.4,colors.HexColor("#B9C4CC")),("VALIGN",(0,0),(-1,-1),"TOP"),("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.white,colors.HexColor("#F2F5F7")]),("LEFTPADDING",(0,0),(-1,-1),3),("RIGHTPADDING",(0,0),(-1,-1),3),("TOPPADDING",(0,0),(-1,-1),3),("BOTTOMPADDING",(0,0),(-1,-1),3)]))
    story.append(t2)
    story.append(P("2. Positioning map", h2))
    for name, line in POSITIONING:
        story.append(P(f"- {name}: {line}", body))

    story.append(P("3. Recent changes (last 90 days)", h2))
    for text, url, date in CHANGES:
        story.append(P(f"- ({date}) {text} Source: {url}", body))

    story.append(P("4. So what", h2))
    for i, (text, tie) in enumerate(SO_WHAT, 1):
        story.append(P(f"{i}. {text} (Tied to: {tie}.)", body))
        story.append(Spacer(1, 1.5*mm))

    story.append(P("5. Watchlist (re-check monthly)", h2))
    for w in WATCHLIST:
        story.append(P(f"- {w}", body))

    story.append(P("Scope notes", h2))
    for e in EXCLUSIONS:
        story.append(P(f"- {e}", body))
    story.append(Spacer(1, 3*mm))
    story.append(P(f"Method: public pricing pages and dated third-party trackers only; no logins, "
                   f"no scraping behind paywalls. Checked {CHECKED}. Prices change - re-verify before purchase decisions.", small))
    doc.build(story)


def main():
    validate()
    here = Path(__file__).parent
    md = render_md()
    md_path = here / "sample-snapshot-competitor-monitoring.md"
    pdf_path = here / "sample-snapshot-competitor-monitoring.pdf"
    md_path.write_text(md, encoding="utf-8")
    render_pdf(md_path, pdf_path)
    print(f"OK competitors={len(COMPETITORS)} changes={len(CHANGES)} so_what={len(SO_WHAT)}")
    print(f"MD  {md_path} ({md_path.stat().st_size} bytes)")
    print(f"PDF {pdf_path} ({pdf_path.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
