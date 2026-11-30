"""Build the offline slides and submission PDFs from the measured rehearsal."""
from __future__ import annotations

import html
import json
from pathlib import Path

import fitz

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "docs" / "submission"
NAVY = (0.03, 0.11, 0.14)
BLUE = (0.03, 0.42, 0.37)
GREEN = (0.05, 0.55, 0.39)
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
         "Public mode: synthetic fixtures, external ingestion disabled. Restricted mode: separate operator and ingestion keys. Clients, timing, feeds and recovery effects are simulated. Carrier callbacks and successful backend sandbox authentication require separate evidence.", 10, GRAY)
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
         "Two rehearsals reproduce 25 of 26 devices verified and seven people needing contact. Recovery effects and replies are simulated; the nudge is proposed. The portal audit exercised 51 presets. Backend requests reached the gateway but returned 401. Carrier callback delivery remains unverified. API logs identify evidence provenance.", 11, GRAY)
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
        {"title": "The network is back. Is the alarm?", "subtitle": "CheckBack / NovaSync / Telstra IoT Fest 2026", "items": [
            "Confirm recovery with a fresh test, not a reconnect.",
            "Give every unresolved case a person responsible for follow-up."],
         "notes": "0:00-0:35. Problem and hook. Introduce Margaret as a synthetic persona. A network restore leaves the provider with the task of checking individual alarms. Team NovaSync: Rashi, Shivendra and Sonal."},
        {"title": "The monitoring team's recovery task", "subtitle": "Customer contact, restarts, tests and technical follow-up", "items": [
            "Two provider conversations described these steps after an outage.",
            "The operator needs a list of devices still awaiting a confirmed alert.",
            "CheckBack combines carrier evidence with the provider's test feed."],
         "notes": "0:35-1:15. Customer value. Evidence comes from the team's 26 November provider-feedback notes. Keep providers anonymous. Two conversations establish workflow needs, not market-wide recovery rates or willingness to pay."},
        {"title": "Live recovery demonstration", "subtitle": "Show the console", "items": [
            "Joan sends a fresh test and is verified.",
            "Arthur's family confirms the test after a guided restart.",
            "Margaret's failed test leaves a named field-support owner."],
         "notes": "1:15-3:00. Demonstrate one proof point at /console. Use Run proof point for the bounded complete scenario; inspect Joan, Arthur and Margaret, then the comparison board. For a longer dynamic walkthrough use Reset, 240x, Outage start, Play, Restore. All recovery effects in this run are simulated. Do not claim carrier-originated callbacks."},
        {"title": "How network signals drive decisions", "subtitle": "Each API contributes to the workflow", "items": [
            "Loss of Connectivity opens the device case.",
            "Network Availability starts recovery after service restoration.",
            "Location APIs investigate mobile losses outside the outage area.",
            "A qualifying provider test confirms that an alert arrived."],
         "notes": "3:00-4:00. Network APIs and system thinking. Show API log provenance. All four adapters have decision roles. Portal requests were observed, but backend authentication still returns 401; local fixture demonstration is valid and labelled. Raw API evidence differs from simulated timeline. Reconnect nudge is proposed."},
        {"title": "Reproduced simulation results", "subtitle": "Two full runs with identical outcomes", "items": [
            f"{metrics['potentially_affected'] - metrics['still_open']} of {metrics['potentially_affected']} alarms verified.",
            f"{metrics['people_needed']} people to contact against a 26-person call-everyone baseline.",
            f"{metrics['median_minutes_to_verified']:g} simulated minutes median among verified cases.",
            "One unresolved case remains assigned to field support."],
         "notes": "4:00-4:50. Value. Source is simulation-results.json. The call-everyone baseline is an assumption; clients, recovery effects and replies are synthetic. Five remote recoveries depend on simulated nudge/device actions. Actual savings require a pilot."},
        {"title": "Built to keep uncertainty visible", "subtitle": "Technical execution, access boundaries and deployment", "items": [
            "Unverified cases stay open; failed tests retain an owner.",
            "Public demo uses synthetic data and disables external ingestion.",
            "Restricted mode separates operator access and signal ingestion.",
            "Container recipe, CI, security tests and repeatable rehearsals."],
         "notes": "4:50-5:40. Technical quality. Explain request limits, validation, security headers, server-only credentials and the offline map. A single-process resettable demo is not a production alarm platform. Container runtime and full browser QA still require independent verification; refer to the release report."},
        {"title": "Provider pilot and commercial model", "subtitle": "Validate the workflow with one provider and a few postcodes", "items": [
            "Run alongside existing monitoring with an approved test feed.",
            "Measure verification time, operator minutes and follow-up visits.",
            "Test a per-device subscription against measured operating savings.",
            "Ask Telstra for sandbox access and an agreed recovery integration."],
         "notes": "5:40-7:00. Commercial thinking and scale. Start with one provider and a few postcodes in shadow mode. An illustrative 500-device cohort at AUD 0.50/device/month is AUD 250 monthly revenue, not a validated price. Integration and API costs must be measured. Avoid invented TAM. Ask for one provider introduction and a technical integration discussion. Finish: verify the alarm, own the exception."},
    ]
    document = fitz.open()
    sections = []
    for index, slide in enumerate(slides):
        page = document.new_page(width=960, height=540)
        page.draw_rect(page.rect, fill=NAVY, color=None)
        page.draw_rect(fitz.Rect(0, 0, 10, 540), fill=(0.65, 0.93, 0.79), color=None)
        text(page, (50, 32, 910, 58), "NOVASYNC / TELSTRA IOT FEST 2026", 12, (0.65, 0.85, 0.77), True)
        text(page, (50, 83, 910, 160), slide["title"], 36, (1, 1, 1), True)
        text(page, (50, 169, 910, 222), slide["subtitle"], 20, (0.67, 0.81, 0.80))
        for item_index, item in enumerate(slide["items"]):
            y = 247 + item_index * 56
            page.draw_circle((57, y + 10), 3, color=None, fill=(0.22, 0.78, 0.6))
            text(page, (77, y - 3, 910, y + 48), item, 19, (1, 1, 1))
        text(page, (50, 505, 910, 532), f"Synthetic demonstration | {index + 1} / {len(slides)}", 10, (0.66, 0.78, 0.90))
        sections.append('<section class="slide"><div class="brand">NOVASYNC / TELSTRA IOT FEST 2026</div>'
                        f'<h1>{html.escape(slide["title"])}</h1><p class="subtitle">{html.escape(slide["subtitle"])}</p>'
                        + '<ul>' + ''.join(f'<li>{html.escape(item)}</li>' for item in slide['items']) + '</ul>'
                        + f'<aside>{html.escape(slide["notes"])}</aside><footer>Synthetic demonstration · {index + 1} / {len(slides)}</footer></section>')
    save(document, "pitch-v2.pdf")  # first-prototype deck; the v3 deck is docs/submission/pitch.html
    template = Path(__file__).with_name("pitch-template.html").read_text(encoding="utf-8")
    content = template.replace("__SLIDES__", "\n".join(sections))
    (OUTPUT / "pitch-v2.html").write_text(content, encoding="utf-8")
    (ROOT / "docs" / "pitch-notes-v2.md").write_text(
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
