"""Build the offline slides and submission PDFs from the measured rehearsal."""
from __future__ import annotations

import html
import json
from pathlib import Path

import fitz

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "docs" / "submission"
NAVY = (0.06, 0.16, 0.26)
BLUE = (0.12, 0.37, 0.75)
GREEN = (0.12, 0.54, 0.37)
GRAY = (0.32, 0.39, 0.45)
PALE = (0.95, 0.97, 0.99)


def text(page, rect, value, size=12, color=NAVY, bold=False):
    remaining = page.insert_textbox(
        fitz.Rect(rect), value, fontsize=size, fontname="hebo" if bold else "helv",
        color=color, lineheight=1.35,
    )
    if remaining < 0:
        raise ValueError(f"Text overflow in {value[:65]!r}")


def page_header(page, title, subtitle):
    page.draw_rect(page.rect, fill=(1, 1, 1), color=None)
    text(page, (38, 25, page.rect.width - 38, 47), "CHECKBACK / NOVASYNC", 10, BLUE, True)
    text(page, (38, 58, page.rect.width - 38, 110), title, 27, NAVY, True)
    text(page, (38, 112, page.rect.width - 38, 153), subtitle, 11, GRAY)


def footer(page, number=1):
    page.draw_line((38, page.rect.height - 40), (page.rect.width - 38, page.rect.height - 40), color=(0.83, 0.88, 0.92))
    text(page, (38, page.rect.height - 31, page.rect.width - 38, page.rect.height - 10),
         f"Telstra IoT Fest 2026 | Synthetic demonstration | {number}", 9, GRAY)


def save(document, name):
    document.set_metadata({"title": "CheckBack " + name.replace("-", " "), "author": "NovaSync"})
    document.save(OUTPUT / name, deflate=True)
    document.close()


def arrow(page, start, end):
    page.draw_line(start, end, color=GRAY, width=1.4)
    dx, dy = end[0] - start[0], end[1] - start[1]
    length = (dx * dx + dy * dy) ** 0.5
    ux, uy = dx / length, dy / length
    page.draw_polyline([end, (end[0] - ux * 7 - uy * 4, end[1] - uy * 7 + ux * 4),
                        (end[0] - ux * 7 + uy * 4, end[1] - uy * 7 - ux * 4), end],
                       color=GRAY, fill=GRAY)


def box(page, rect, title, body):
    page.draw_rect(fitz.Rect(rect), color=(0.78, 0.84, 0.91), fill=PALE, radius=0.08)
    x0, y0, x1, y1 = rect
    text(page, (x0 + 12, y0 + 10, x1 - 12, y0 + 34), title, 12, NAVY, True)
    text(page, (x0 + 12, y0 + 37, x1 - 12, y1 - 7), body, 10, GRAY)


def build_architecture():
    document = fitz.open()
    page = document.new_page(width=842, height=595)
    page_header(page, "System architecture", "Carrier evidence and provider tests drive recovery and follow-up.")
    box(page, (38, 158, 400, 236), "Telstra adapter and loss webhook",
        "Outage status, connectivity loss and location APIs\nPer-call live or fallback evidence")
    box(page, (442, 158, 804, 236), "Provider monitoring feed",
        "Timestamp, sequence, route and recipient\nFamily confirmation where configured")
    box(page, (38, 270, 400, 355), "Outage and location triage",
        "Group explained losses\nInvestigate mobile losses outside the outage")
    box(page, (442, 270, 804, 355), "Fresh-test verification",
        "Cellular test after restore; backup after case opening\nSeparate backup evidence and recipient checks")
    box(page, (38, 392, 400, 478), "Paced recovery and operator console",
        "Wait, simulated remote action, guided restart\nUnresolved case keeps a named owner")
    box(page, (442, 392, 804, 478), "SQLite evidence and API log",
        "Case history, messages and test evidence\nLocal records and interactive map geometry")
    arrow(page, (219, 236), (219, 270))
    arrow(page, (623, 236), (623, 270))
    arrow(page, (219, 355), (219, 392))
    arrow(page, (623, 355), (623, 374))
    page.draw_line((623, 374), (219, 374), color=GRAY, width=1.4)
    arrow(page, (400, 435), (442, 435))
    text(page, (38, 497, 804, 540),
         "Verified rehearsals use local fixtures. Clients, outage timing, device feeds, recovery effects and replies are simulated. The reconnect nudge is proposed. Live sandbox calls and carrier callbacks require separate verification.", 10, GRAY)
    footer(page)
    page.get_pixmap(matrix=fitz.Matrix(2, 2)).save(OUTPUT / "architecture.png")
    save(document, "architecture.pdf")


def build_api_explanation():
    document = fitz.open()
    page = document.new_page(width=595, height=842)
    page_header(page, "API decisions and test evidence", "Each network signal changes the recovery workflow.")
    rows = [
        ("Loss of Connectivity", "A SIM loss opens a case and triggers an outage check. Reason codes inform the investigation."),
        ("Network Availability", "Outage area explains related drops. Service restoration starts verification at the recorded restore time."),
        ("Location Verification", "Checks mobile pendants against the outage area. An out-of-area loss receives a separate investigation."),
        ("Location Retrieval", "Provides an approximate area for unexplained mobile loss and a second outage check."),
        ("Provider test evidence", "A newer sequence and a valid timestamp after restoration verify cellular recovery. Backup and unexplained cases use case-open time. Family monitoring requires receipt confirmation."),
    ]
    y = 165
    for title, body in rows:
        text(page, (38, y, 557, y + 24), title, 14, BLUE, True)
        text(page, (38, y + 29, 557, y + 87), body, 11)
        y += 105 if title == "Provider test evidence" else 87
    text(page, (38, 635, 557, 661), "Verified implementation", 15, NAVY, True)
    text(page, (38, 668, 557, 774),
         "Two rehearsals used local fixtures and reproduced 25 of 26 devices verified, with seven people needing contact. Recovery actions, device feeds and replies are simulated. The reconnect nudge is a proposed API. Each sandbox log row distinguishes live success from fallback. Sandbox calls and carrier-originated callbacks remain unverified without team credentials.", 11, GRAY)
    footer(page)
    save(document, "apis-and-signals.pdf")


def build_impact(metrics):
    document = fitz.open()
    page = document.new_page(width=595, height=842)
    page_header(page, "Use case and measured outcomes", "Personal-alarm monitoring teams checking recovery after a mobile outage.")
    text(page, (38, 163, 557, 251),
         "Teams need to know which devices can deliver an alert again and which clients need follow-up. Two provider conversations recorded by the team described customer contact, restarts, testing and technical support. CheckBack joins carrier signals with provider tests and gives unresolved cases an owner.", 12)
    rows = [
        ("Potentially affected", metrics["potentially_affected"]),
        ("Verified automatically, including backup", metrics["verified_auto"]),
        ("Verified after simulated remote action", metrics["fixed_remotely"]),
        ("Verified after guided restart", metrics["fixed_guided"]),
        ("Unresolved with a field-support owner", metrics["still_open"]),
        ("People to contact / call-everyone baseline", f"{metrics['people_needed']} / 26"),
        ("Median among verified cases after restore", f"{metrics['median_minutes_to_verified']:g} simulated min"),
    ]
    y = 270
    for index, (label, value) in enumerate(rows):
        page.draw_rect(fitz.Rect(38, y, 557, y + 32), fill=PALE if index % 2 == 0 else (1, 1, 1), color=None)
        text(page, (48, y + 7, 415, y + 31), label, 10)
        text(page, (424, y + 7, 551, y + 31), str(value), 10, GREEN, True)
        y += 32
    text(page, (38, 516, 557, 588),
         "The baseline assumes contacting every affected client. Clients, timing, device feeds, recovery effects and replies are simulated. The result demonstrates the workflow under these assumptions. Actual savings and recovery rates need a provider pilot.", 11, GRAY)
    text(page, (38, 603, 557, 630), "Buyer and pilot", 16, NAVY, True)
    text(page, (38, 639, 557, 774),
         "The buyer hypothesis is an alarm provider, with per-device subscription pricing to test. Start with one provider and a few postcodes in shadow mode alongside existing monitoring. Measure verification time, operator minutes, clients contacted, false escalations and unresolved cases. Integrate an approved test feed, restart procedures, data permissions and carrier access. Evaluate measured staff time and visits saved against software, integration and API costs.", 11)
    footer(page)
    save(document, "use-case-and-impact.pdf")


def build_slides(metrics):
    slides = [
        {"title": "CheckBack", "subtitle": "Recovery verification for personal alarms", "items": [
            "When service returns, confirm which alarms can deliver an alert again.",
            "Give every unresolved case a person responsible for follow-up."],
         "notes": "0:00-0:45. Introduce Margaret as a synthetic persona. A network restore leaves the provider with the task of checking individual alarms. Team NovaSync."},
        {"title": "The monitoring team's recovery task", "subtitle": "Customer contact, restarts, tests and technical follow-up", "items": [
            "Two provider conversations described these steps after an outage.",
            "The operator needs a list of devices still awaiting a confirmed alert.",
            "CheckBack combines carrier evidence with the provider's test feed."],
         "notes": "0:45-1:30. Evidence comes from the team's 26 November provider-feedback notes. Keep providers anonymous unless permission is obtained. Avoid claiming a general recovery rate from two conversations."},
        {"title": "Live recovery demonstration", "subtitle": "Show the console", "items": [
            "Joan sends a fresh test and is verified.",
            "Arthur's family confirms the test after a guided restart.",
            "Margaret's failed test leaves a named field-support owner."],
         "notes": "1:30-3:30. Open the console. Reset, set 240x, Outage start, Play. Let Ken's 05:40 branch appear if showing location, then Restore. Show three cases and the comparison board. API replies, timing and recovery effects are simulated in this rehearsed run."},
        {"title": "How network signals drive decisions", "subtitle": "Each API contributes to the workflow", "items": [
            "Loss of Connectivity opens the device case.",
            "Network Availability starts recovery after service restoration.",
            "Location APIs investigate mobile losses outside the outage area.",
            "A qualifying provider test confirms that an alert arrived."],
         "notes": "3:30-4:30. Show API log rows if requested. Carrier calls are live only when a successful row says live. Reconnect nudge is proposed. Fresh tests enforce timestamp, sequence and recipient checks. Family confirmation remains required."},
        {"title": "Reproduced simulation results", "subtitle": "Two full runs with identical outcomes", "items": [
            f"{metrics['potentially_affected'] - metrics['still_open']} of {metrics['potentially_affected']} alarms verified.",
            f"{metrics['people_needed']} people to contact against a 26-person call-everyone baseline.",
            f"{metrics['median_minutes_to_verified']:g} simulated minutes median among verified cases.",
            "One unresolved case remains assigned to field support."],
         "notes": "4:30-5:30. Source is simulation-results.json. Clients, recovery effects and responses are synthetic. The call-everyone baseline is a scenario assumption. Five remote recoveries depend on the simulated proposed nudge and device commands. Actual savings require a pilot."},
        {"title": "Provider pilot and commercial model", "subtitle": "Validate the workflow with one provider and a few postcodes", "items": [
            "Run alongside existing monitoring with an approved test feed.",
            "Measure verification time, operator minutes and follow-up visits.",
            "Test a per-device subscription against measured operating savings.",
            "Ask Telstra for sandbox access and an agreed recovery integration."],
         "notes": "5:30-7:00. Explain data permissions, approved restart procedures and human follow-up. The first pilot establishes recovery rates and willingness to pay. Expansion follows pilot evidence. Ask for one provider introduction and a technical integration discussion."},
    ]
    document = fitz.open()
    sections = []
    for index, slide in enumerate(slides):
        page = document.new_page(width=960, height=540)
        page.draw_rect(page.rect, fill=NAVY, color=None)
        text(page, (50, 32, 910, 58), "NOVASYNC / TELSTRA IOT FEST 2026", 12, (0.55, 0.75, 1), True)
        text(page, (50, 83, 910, 160), slide["title"], 36, (1, 1, 1), True)
        text(page, (50, 169, 910, 222), slide["subtitle"], 20, (0.66, 0.78, 0.90))
        for item_index, item in enumerate(slide["items"]):
            y = 247 + item_index * 56
            page.draw_circle((57, y + 10), 3, color=None, fill=(0.22, 0.78, 0.6))
            text(page, (77, y - 3, 910, y + 48), item, 19, (1, 1, 1))
        text(page, (50, 505, 910, 532), f"Synthetic demonstration | {index + 1} / {len(slides)}", 10, (0.66, 0.78, 0.90))
        sections.append('<section class="slide"><div class="brand">NOVASYNC / TELSTRA IOT FEST 2026</div>'
                        f'<h1>{html.escape(slide["title"])}</h1><p class="subtitle">{html.escape(slide["subtitle"])}</p>'
                        + '<ul>' + ''.join(f'<li>{html.escape(item)}</li>' for item in slide['items']) + '</ul>'
                        + f'<aside>{html.escape(slide["notes"])}</aside><footer>Synthetic demonstration · {index + 1} / {len(slides)}</footer></section>')
    save(document, "pitch.pdf")
    content = """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>CheckBack presentation</title><style>
*{box-sizing:border-box}body{margin:0;background:#102a43;color:white;font:22px 'Segoe UI',Arial,sans-serif}
.slide{min-height:100vh;padding:5vh 6vw 10vh;display:none;position:relative}.slide.active{display:block}
.brand{font-size:14px;font-weight:700;letter-spacing:.09em;color:#91bfff}h1{font-size:clamp(32px,4vw,64px);max-width:1100px;margin:5vh 0 2vh;line-height:1.1}
.subtitle{color:#b2c9df;font-size:clamp(20px,2.2vw,34px);margin:0 0 5vh}ul{padding-left:26px;max-width:1100px}li{margin:2vh 0;line-height:1.45}li::marker{color:#38c799}
aside{display:none;background:#1b3a56;color:#d9e9f8;padding:15px;font-size:16px;max-width:1100px}.notes aside{display:block}footer{font-size:13px;color:#b2c9df;position:absolute;bottom:26px}
nav{position:fixed;bottom:16px;right:24px;display:flex;gap:8px;z-index:2}button,a{font:14px 'Segoe UI',Arial,sans-serif;border:1px solid #809ab2;background:#173b5c;color:white;border-radius:6px;padding:8px 12px;text-decoration:none;cursor:pointer}button:focus-visible,a:focus-visible{outline:3px solid #75a7f5}
@page{size:landscape;margin:0}@media print{.slide{display:block;page-break-after:always;height:100vh}nav,aside{display:none!important}}
</style><main>""" + ''.join(sections) + """</main><nav aria-label="Presentation controls"><button id="previous">Previous</button><button id="next">Next</button><button id="notes">Notes</button><a id="console" href="/" target="_blank" rel="noopener">Open console</a></nav>
<script>if(location.protocol==='file:')document.querySelector('#console').href='http://127.0.0.1:8000/';const slides=[...document.querySelectorAll('.slide')];let index=0;function show(next){index=Math.max(0,Math.min(slides.length-1,next));slides.forEach((slide,i)=>slide.classList.toggle('active',i===index));document.querySelector('#previous').disabled=index===0;document.querySelector('#next').disabled=index===slides.length-1}document.querySelector('#previous').onclick=()=>show(index-1);document.querySelector('#next').onclick=()=>show(index+1);document.querySelector('#notes').onclick=()=>document.body.classList.toggle('notes');document.addEventListener('keydown',event=>{if(['ArrowRight','ArrowLeft',' '].includes(event.key)){event.preventDefault();show(index+(event.key==='ArrowLeft'?-1:1))}if(event.key.toLowerCase()==='n')document.body.classList.toggle('notes')});show(0);</script></html>"""
    (OUTPUT / "pitch.html").write_text(content, encoding="utf-8")
    (ROOT / "docs" / "pitch-notes.md").write_text(
        "# Seven-minute presentation notes\n\n" + "\n\n".join(
            f"## {slide['title']}\n\n{slide['notes']}" for slide in slides), encoding="utf-8")


if __name__ == "__main__":
    OUTPUT.mkdir(parents=True, exist_ok=True)
    results = json.loads((OUTPUT / "simulation-results.json").read_text(encoding="utf-8-sig"))
    metrics = results["runs"][0]
    assert results["runs"][0] == results["runs"][1]
    build_architecture()
    build_api_explanation()
    build_impact(metrics)
    build_slides(metrics)
    print(f"Submission materials written to {OUTPUT}")
