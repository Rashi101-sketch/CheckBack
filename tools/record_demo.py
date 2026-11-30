"""Record a captioned screen video of the CheckBack judge-mode story (draft demo video).

It drives /judge in Microsoft Edge (Playwright, channel "msedge": no browser download), adds the
narration from docs/video-script.md as on-screen captions, records Sam's phone (/family/D102) at the
same time, and shows it on screen during the live moment. Output: an MP4 (H.264).

    python -m pip install playwright==1.49.1 imageio-ffmpeg==0.5.1
    python tools/record_demo.py --base http://127.0.0.1:8000 --out checkback-demo.mp4

Run the server first (ideally `.\\start-demo.ps1 -Mode live` so the badge says LIVE). The team can
re-record with real phones and a voiceover; this script makes a complete silent, captioned draft.
"""
from __future__ import annotations

import argparse
import base64
import json
import subprocess
import tempfile
import time
import urllib.request
from pathlib import Path

import imageio_ffmpeg
from playwright.sync_api import Page, sync_playwright

W, H = 1600, 900
PHONE_W, PHONE_H = 390, 780

CAPTION_JS = """(text) => {
  let el = document.getElementById('__cap');
  if (!el) {
    el = document.createElement('div');
    el.id = '__cap';
    Object.assign(el.style, {position: 'fixed', left: '50%', bottom: '70px', transform: 'translateX(-50%)',
      maxWidth: '1250px', background: 'rgba(5,16,27,.9)', color: '#fff', font: '600 25px/1.4 Inter, Segoe UI, sans-serif',
      padding: '14px 26px', borderRadius: '14px', zIndex: 99999, textAlign: 'center',
      boxShadow: '0 10px 30px rgba(0,0,0,.45)', border: '1px solid rgba(52,211,153,.35)'});
    document.body.appendChild(el);
  }
  el.textContent = text;
  el.style.display = text ? 'block' : 'none';
}"""


def api(base: str, path: str, body: dict | None = None) -> dict:
    req = urllib.request.Request(base + path, method="POST" if body is not None else "GET",
                                 data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.loads(r.read() or b"{}")


def caption(page: Page, text: str) -> None:
    page.evaluate(CAPTION_JS, text)


def settle(page: Page, extra: float = 0.0) -> None:
    """Wait until judge mode has finished moving the demo to the step's moment."""
    page.wait_for_timeout(600)
    page.wait_for_function("() => !document.querySelector('[class*=\"bg-ink/40\"]')", timeout=90_000)
    page.wait_for_timeout(int(extra * 1000))


PHONE_JS = """(src) => {
  let el = document.getElementById('__phone');
  if (!src) { if (el) el.remove(); return; }
  if (!el) {
    el = document.createElement('img');
    el.id = '__phone';
    Object.assign(el.style, {position: 'fixed', left: '40px', bottom: '78px', width: '280px', zIndex: 99998,
      border: '5px solid #34D399', borderRadius: '24px', background: '#fff', boxShadow: '0 14px 40px rgba(0,0,0,.55)'});
    document.body.appendChild(el);
  }
  el.src = src;
}"""


def record(base: str, out: Path) -> None:
    api(base, "/api/sim/reset", {})
    api(base, "/api/sim/autopilot", {"on": True})
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge", headless=True)
        # bypass_csp: CheckBack's policy (rightly) forbids eval, which Playwright's page-side waits use.
        main_ctx = browser.new_context(viewport={"width": W, "height": H}, record_video_dir=tmp,
                                       record_video_size={"width": W, "height": H}, bypass_csp=True)
        # Sam's phone is not recorded separately: during the live moment it is screenshotted twice a second
        # and shown on the main page, so phone and console stay in sync in one recording.
        phone_ctx = browser.new_context(viewport={"width": PHONE_W, "height": PHONE_H})
        page = main_ctx.new_page()
        phone = phone_ctx.new_page()
        phone.goto(base + "/family/D102")  # this phone now plays Sam (no scripted replies)

        def show_phone(on: bool = True) -> None:
            src = "data:image/png;base64," + base64.b64encode(phone.screenshot()).decode() if on else ""
            page.evaluate(PHONE_JS, src)

        def hold(seconds: float, with_phone: bool = False) -> None:
            end = time.monotonic() + seconds
            while time.monotonic() < end:
                if with_phone:
                    show_phone()
                page.wait_for_timeout(450)

        def step(text: str, seconds: float, with_phone: bool = False) -> None:
            caption(page, text)
            hold(seconds, with_phone)

        def next_step() -> None:
            caption(page, "")  # no stale caption while the live system moves to the next moment
            page.keyboard.press("ArrowRight")
            settle(page, 1.0)

        page.goto(base + "/judge?step=problem")
        page.wait_for_selector("text=Call")
        step("After a mobile outage, the network comes back, but personal alarms don't always. "
             "The providers we spoke to call every customer to check.", 8)
        next_step()
        step("CheckBack makes every alarm prove it works, fixes what it can remotely, "
             "and gives every remaining case to a named person.", 7)
        next_step()
        step("One provider's alarms in Footscray, all checked in. Every person and alarm here is synthetic; "
             "every Telstra answer is a real sandbox response.", 6)
        next_step()
        step("Telstra's Network Availability API reports an outage in Footscray 3011: the sandbox's own record. "
             "Loss of Connectivity shows exactly which alarm SIMs dropped.", 9)
        next_step()
        step("Ken's pendant goes silent. Location Verification: not in the outage area. Location Retrieval: in the city. "
             "Network Availability: no outage there. So a person calls his wife now.", 12)
        next_step()
        step("Service is back. Reconnecting isn't enough: an alarm counts as protected only when a fresh test "
             "reaches a person. Watch the counters.", 8)
        next_step()
        step("Arthur's pendant is still stuck. CheckBack drafted a text to his daughter Sam. People approve every action.",
             5, with_phone=True)
        approve = page.get_by_role("button", name="Approve the text to Sam")
        if approve.count():
            approve.first.click()
            step("Approved. Sam's phone (bottom left) gets the provider's restart steps.", 5, with_phone=True)
        page.get_by_role("button", name="No phones? Simulate it").click()
        caption(page, "Sam restarts the pendant, it sends a fresh test, and Sam confirms it arrived.")
        deadline = time.monotonic() + 60
        while not page.get_by_text("Arthur is protected.").count() and time.monotonic() < deadline:
            hold(0.5, with_phone=True)
        step("Arthur is protected: fixed by a guided restart, confirmed by family.", 4, with_phone=True)
        show_phone(False)

        page.goto(base + "/console")
        page.wait_for_selector("text=Recovery queue")
        page.get_by_role("button", name="Ask the Copilot").click()
        page.wait_for_timeout(800)
        page.get_by_role("button", name="Who is still unprotected, and why?").click()
        step("The Recovery Copilot answers from the same evidence and drafts messages. It can't send or close anything.", 8)

        page.goto(base + "/judge?step=proof")
        settle(page, 0.5)
        step("Same outage, three ways: unknown for a day; call all 53 clients; or six people, each named.", 10)
        next_step()
        step("We're asking for a three-month shadow pilot with one alarm provider. On Telstra, recovery is proven in minutes.", 8)
        caption(page, "")
        page.wait_for_timeout(1500)

        video = page.video.path()
        main_ctx.close()
        phone_ctx.close()
        browser.close()
        out.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loglevel", "error", "-i", str(video),
                        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "21", "-preset", "medium",
                        "-movflags", "+faststart", str(out)], check=True)
    print(f"wrote {out}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--base", default="http://127.0.0.1:8000")
    ap.add_argument("--out", type=Path, default=Path("checkback-demo.mp4"))
    args = ap.parse_args()
    record(args.base.rstrip("/"), args.out)
