"""Make the narrated demo video (about three minutes) from the running app.

    python -m pip install playwright edge-tts
    python tools/make_video.py --base http://127.0.0.1:8000 --out checkback-demo.mp4

It drives the real app in Microsoft Edge and records the browser's own frames as they are painted, so
motion is smooth. Graphic scenes are animated pages (tools/video_fx.py); over the app it zooms, moves a
cursor, rings what matters and shows which network signal is firing. Narration is a neural voice
(edge-tts, needs internet); ffmpeg (on PATH) assembles it.
Run it against a server nobody else is using: it resets the demo and jumps between chapters.
Scenes are recorded in the order the demo's state needs, then assembled in the order of the story.
"""
from __future__ import annotations

import argparse
import asyncio
import base64
import subprocess
import time
from pathlib import Path

import edge_tts
from playwright.async_api import Page, async_playwright

from video_fx import FX, GRAPHIC_CUES, GRAPHICS, H, W, flow, page_html

VOICE, RATE = "en-US-AvaMultilingualNeural", "+12%"   # the most natural female voice; en-AU-NatashaNeural is Australian
LEAD, TAIL = 0.35, 0.5                   # seconds of quiet before and after each scene's narration
NOTE = "Synthetic alarm fleet  ·  network diagnosis answers are simulated in the real API formats"
# Captions show the left-hand spelling; the voice is given the right-hand one so it says the word, not the letters.
SAY = {"SIM": "sim", "SIMs": "sims", "IoT": "I o T", "CheckBack": "Check Back", "API": "A P I"}

# Each scene: its place in the finished video, chapter label, judging criterion, narration.
SCENES = {
    "hook": (1, "The problem", "Customer value",
             "More than three hundred thousand Australians rely on a personal alarm. Most are older, and many live "
             "alone. Each alarm has a SIM card inside. When the mobile network goes down, the alarm goes silent. "
             "When the network comes back, some alarms don't."),
    "numbers": (2, "The problem", "Customer value",
                "It happens. One outage in twenty twenty-five lasted thirteen hours. This July, Telstra ran three "
                "hundred and ninety-five welfare checks in a day. So providers phone every customer: fifty-three calls "
                "for one suburb. And when a single alarm goes quiet, the script never changes: please switch it off "
                "and on."),
    "idea": (3, "The idea", "Innovation and system thinking",
             "But a restart cannot fix a suspended SIM, or charge a flat battery. The network already knows which "
             "problem it is. So CheckBack asks the network first, takes the one step that can work, and makes the "
             "alarm prove it is back."),
    "outage": (4, "The outage", "Use of network APIs",
               "Here is an outage, from Telstra's own Network Availability record. Loss of Connectivity shows exactly "
               "which alarm SIMs dropped: forty-seven. Nobody is called. The outage explains it."),
    "ken": (5, "Ken", "Use of network APIs",
            "Ken's pendant is silent too, but Location Verification says he is not in the outage area. His silence "
            "is unexplained, so a person calls his wife now, not hours later."),
    "restore": (6, "Service returns", "Innovation and system thinking",
                "Service returns. Reconnecting is not proof: each alarm must send a fresh test that reaches a person. "
                "For the twenty that don't, CheckBack reads the SIM record and the session, and diagnoses each one."),
    "arthur": (7, "Arthur", "Innovation and system thinking",
               "Arthur's SIM is active, but it never came back. A network reset cannot reach it, and a text message "
               "cannot be delivered. Both steps are skipped, and his daughter is asked to restart it straight away."),
    "device": (8, "One alarm, by hand", "Technical execution and demo",
               "Now one alarm. Its battery drains to zero. The server names the most likely cause: a flat battery, "
               "because its last message was a low battery warning. So the ask is simply: charge it. No technician. "
               "Once charged, it switches itself on and passes a fresh test."),
    "damage": (9, "One alarm, by hand", "Technical execution and demo",
               "Drop it in water, and no warning arrives. Now the likeliest cause is damage, and a technician is the "
               "right call."),
    "lab": (10, "The API we propose", "Bonus: new APIs",
            "A suspended SIM is different again. Nobody is called, because a restart can never fix it. And the "
            "reconnect API we propose to Telstra refuses to act. The refusal is itself a diagnosis."),
    "arch": (11, "Architecture", "Use of network APIs",
             "Underneath, six network signals feed one rule engine: signal, diagnosis, action, proof. Telstra only "
             "sees SIM numbers and areas. Names stay with the provider."),
    "report": (12, "Measured", "Customer value",
               "The same outage, measured. Forty-six of forty-seven alarms proven protected. Six people needed, instead "
               "of fifty-three calls. Fourteen stuck alarms fixed without contacting anyone."),
    "money": (13, "Feasibility", "Feasibility and commercial",
              "For a provider with two thousand clients, calling everyone after one outage costs about two hundred "
              "staff hours. CheckBack would cost fifty cents to a dollar per alarm, per month, as an add-on to "
              "Telstra's IoT SIMs."),
    "close": (14, "The ask", "Feasibility and commercial",
              "Other tools notice the silence. CheckBack names the cause, fixes what it can, and proves the alarm "
              "works. Fewer calls for providers. Peace of mind for families. We are asking for a three-month pilot "
              "with one Victorian provider."),
}
RECORD_ORDER = ["hook", "numbers", "idea", "arch", "outage", "ken", "restore", "arthur", "report",
                "device", "damage", "lab", "money", "close"]


async def post(page: Page, path: str, body: dict | None = None) -> None:
    await page.evaluate("([p, b]) => fetch(p, {method: 'POST', headers: {'Content-Type': 'application/json'}, "
                        "body: JSON.stringify(b)}).then(r => r.text())", [path, body or {}])


async def open_app(page: Page, url: str, wait: int = 2200) -> None:
    await page.goto(url)
    await page.wait_for_timeout(wait)
    await page.evaluate(FX)


async def narrate(name: str, text: str, work: Path) -> tuple[float, list[tuple[float, float, str]]]:
    """Speak one scene. Returns its length and caption chunks (start, end, text) from the word timings."""
    audio, words = work / f"{name}.mp3", []
    tokens = text.split()

    def say(token: str) -> str:  # keep the punctuation, swap the word
        core = token.strip(".,:;?!")
        return token.replace(core, SAY[core]) if core in SAY else token
    spoken = [say(t) for t in tokens]
    with audio.open("wb") as f:
        async for chunk in edge_tts.Communicate(" ".join(spoken), VOICE, rate=RATE, boundary="WordBoundary").stream():
            if chunk["type"] == "audio":
                f.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                words.append((chunk["offset"] / 1e7, (chunk["offset"] + chunk["duration"]) / 1e7))
    length = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                                   str(audio)], capture_output=True, text=True).stdout.strip())
    if len(words) == sum(len(x.split()) for x in spoken):  # one caption word can be several spoken ones
        merged, at = [], 0
        for x in spoken:
            n = len(x.split())
            merged.append((words[at][0], words[at + n - 1][1]))
            at += n
        words = merged
    else:  # the voice split words differently: spread the caption words evenly instead
        words = [(length * i / len(tokens), length * (i + 1) / len(tokens)) for i in range(len(tokens))]
    chunks, current, start = [], [], 0.0
    for token, (a, b) in zip(tokens, words):
        if not current:
            start = a
        current.append(token)
        if len(current) >= 9 or (token[-1] in ".,:;?!" and len(current) >= 4):
            chunks.append((start, b, " ".join(current)))
            current = []
    if current:
        chunks.append((start, words[-1][1], " ".join(current)))
    chunks = [(a, (chunks[i + 1][0] if i + 1 < len(chunks) else length + 0.3), t) for i, (a, _, t) in enumerate(chunks)]
    return length, chunks


def ass_time(t: float) -> str:
    return f"{int(t // 3600)}:{int(t % 3600 // 60):02d}:{t % 60:05.2f}"


def write_ass(path: Path, chapter: str, criterion: str, chunks, length: float) -> None:
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,Segoe UI Semibold,35,&H00FFFFFF,&H00FFFFFF,&H002B1B0B,&H002B1B0B,0,0,0,0,100,100,0,0,3,9,0,2,60,60,23,1
Style: Chap,Segoe UI Semibold,25,&H00FFFFFF,&H00FFFFFF,&H002B1B0B,&H002B1B0B,0,0,0,0,100,100,0,0,3,7,0,7,128,60,14,1
Style: Crit,Segoe UI,22,&H00697164,&H00697164,&H00F4F7F7,&H00F4F7F7,0,0,0,0,100,100,0,0,1,0,0,7,128,60,17,1
Style: Note,Segoe UI,18,&H00B8A394,&H00B8A394,&H00F4F7F7,&H00F4F7F7,0,0,0,0,100,100,0,0,1,0,0,9,60,128,20,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    end = ass_time(length + LEAD + TAIL)
    offset = 128 + 30 + int(len(chapter) * 14.5)
    lines = [f"Dialogue: 0,0:00:00.00,{end},Chap,,0,0,0,,{chapter}",
             f"Dialogue: 0,0:00:00.00,{end},Crit,,{offset},0,0,,Judging  ·  {criterion}",
             f"Dialogue: 0,0:00:00.00,{end},Note,,0,0,0,,{NOTE}"]
    lines += [f"Dialogue: 1,{ass_time(a + LEAD)},{ass_time(b + LEAD)},Cap,,0,0,0,,{t}" for a, b, t in chunks]
    path.write_text(head + "\n".join(lines) + "\n", encoding="utf-8")


class Recorder:
    """The browser's own painted frames (CDP screencast), each stamped with when it arrived."""

    def __init__(self, cdp, folder: Path) -> None:
        self.cdp, self.folder, self.frames, self.start = cdp, folder, [], 0.0
        folder.mkdir(parents=True, exist_ok=True)
        for old in folder.glob("*.jpg"):
            old.unlink()
        cdp.on("Page.screencastFrame", self._frame)

    def _frame(self, event: dict) -> None:
        asyncio.ensure_future(self.cdp.send("Page.screencastFrameAck", {"sessionId": event["sessionId"]}))
        if not self.start:
            return
        name = f"{len(self.frames):05d}.jpg"
        (self.folder / name).write_bytes(base64.b64decode(event["data"]))
        self.frames.append((max(0.0, time.monotonic() - self.start), name))

    async def begin(self) -> None:
        await self.cdp.send("Page.startScreencast", {"format": "jpeg", "quality": 92, "everyNthFrame": 1})
        self.start = time.monotonic()

    async def end(self) -> None:
        self.start = 0.0
        await self.cdp.send("Page.stopScreencast")
        self.cdp.remove_listener("Page.screencastFrame", self._frame)

    def concat_file(self, length: float) -> Path:
        lines = []
        for i, (t, name) in enumerate(self.frames):
            at = 0.0 if i == 0 else t
            nxt = self.frames[i + 1][0] if i + 1 < len(self.frames) else length
            if at >= length:
                break
            lines += [f"file '{name}'", f"duration {max(0.01, min(nxt, length) - at):.3f}"]
        lines.append(f"file '{self.frames[-1][1]}'")
        path = self.folder / "frames.txt"
        path.write_text("\n".join(lines), encoding="utf-8")
        return path


NUDGE = "document.body.style.outline = document.body.style.outline ? '' : '0 solid transparent'"  # forces a first frame


async def play(name: str, page: Page, base: str) -> list[tuple[float, object]]:
    """Put the app where the scene needs it. Returns cues: (fraction of the narration, JavaScript or coroutine)."""
    if name in GRAPHICS:
        body, css = GRAPHICS[name]
        await page.goto(base + "/api/health")  # same origin, so the page can use the app's fonts
        await page.set_content(page_html(base, body, css))
        await page.evaluate(FX)
        await page.wait_for_timeout(500)
        return GRAPHIC_CUES[name]
    if name == "outage":
        await open_app(page, base + "/console", 1500)
        await post(page, "/api/sim/reset")
        await page.wait_for_timeout(1500)
        return [(0.0, flow([], 0) + ";void fetch('/api/sim/chapter',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({id:'outage'})})"),
                (0.40, flow([0], 1)),
                (0.48, "fx.zoom('.leaflet-container',1.3)"),
                (0.74, "fx.zoom()"),
                (0.84, flow([0, 1]) + ";fx.ring('div[title*=\"Offline because\"]',null,'47 alarm SIMs dropped: explained by the outage',2600,true)")]
    if name == "ken":
        await post(page, "/api/sim/chapter", {"id": "ken"})
        await open_app(page, base + "/console")
        return [(0.02, flow([0, 1], 2) + ";await fx.click('button.group','Ken')"),
                (0.24, "fx.scrollBy('aside .overflow-y-auto',300)"),
                (0.38, flow([0, 1], -1, 2) + ";fx.ring('aside li','Location Verification','Not in the outage area',2800)"),
                (0.70, flow([0, 1, 2], 6) + ";fx.ring('aside div.rounded-xl.p-4',null,'So a person calls now',2600)")]
    if name == "restore":
        await open_app(page, base + "/console", 1200)
        await post(page, "/api/sim/chapter", {"id": "restore"})
        await post(page, "/api/sim/speed", {"speed": 105})
        await page.wait_for_timeout(1500)
        return [(0.02, flow([0, 1], 7) + ";void fetch('/api/sim/play',{method:'POST',headers:{'Content-Type':'application/json'},body:'{}'})"),
                (0.16, "fx.zoom('div.grid.grid-cols-3.gap-2',1.32)"),
                (0.56, "fx.zoom()"),
                (0.62, flow([0, 1, 7], 3)), (0.74, flow([0, 1, 7, 3], 4)), (0.86, flow([0, 1, 7, 3, 4], 5))]
    if name == "arthur":
        await post(page, "/api/sim/pause")
        await post(page, "/api/sim/chapter", {"id": "recovery"})
        await post(page, "/api/sim/pause")
        await open_app(page, base + "/console")
        return [(0.02, flow([0, 1, 3, 4], 5) + ";await fx.click('button.group','Arthur')"),
                (0.26, "fx.ring('aside div.overflow-hidden.rounded-xl',null,'Diagnosis: it never came back',2600)"),
                (0.52, "fx.ring('aside ul.mt-2',null,'Two steps skipped: they could not work',2800)"),
                (0.80, flow([0, 1, 3, 4, 5], 6) + ";fx.scrollBy('aside .overflow-y-auto',260)")]
    if name == "report":
        await post(page, "/api/sim/chapter", {"id": "proof"})
        await post(page, "/api/sim/pause")
        await open_app(page, base + "/report")
        return [(0.10, "fx.zoom('main div.grid.grid-cols-2',1.32)"),
                (0.22, "fx.ring('main div.grid.grid-cols-2 > div','Protected',null,2200)"),
                (0.42, "fx.ring('main div.grid.grid-cols-2 > div','People needed',null,2200)"),
                (0.64, "fx.zoom('main section',1.28)"),
                (0.76, "fx.ring('main section p.mt-3',null,null,2600)")]
    if name == "device":
        await open_app(page, base + "/console")
        await page.evaluate("""document.querySelector("[title=\\"Simulate Joan's alarm\\"]").click()""")
        await page.wait_for_timeout(1500)
        card = "section[aria-label=\"Most likely cause\"]"
        return [(0.06, flow([], 1) + ";await fx.click('dialog .demo-control','Drain the battery')"),
                (0.20, flow([1], 0)),
                (0.30, flow([1, 0], 5) + f";fx.ring('{card}',null,'The server names the most likely cause',3000)"),
                (0.52, flow([1, 0, 5], 6) + ";await fx.click('dialog .demo-control','Charge the battery')"),
                (0.90, flow([1, 0, 5, 6], 7))]
    if name == "damage":
        card = "section[aria-label=\"Most likely cause\"]"
        return [(0.05, flow([], 1) + ";await fx.click('dialog .demo-control','Drop it in water')"),
                (0.50, flow([1, 0], 5) + f";fx.ring('{card}',null,'No warning arrived: most likely damage',2600)")]
    if name == "lab":
        await open_app(page, base + "/lab")
        suspend = """const s = await (await fetch('/api/state')).json();
          const busy = new Set(s.cases.filter(c => c.group !== 'protected').map(c => c.device_id));
          const pick = s.devices.find(d => d.carrier === 'Telstra' && d.connected && d.id > 'D107' && !busy.has(d.id)
            && !d.model.includes('SMS') && !(s.battery_demos || {})[d.id]);
          await fetch('/api/sim/network/' + pick.id, {method: 'POST', headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({fault: 'sim_suspended'})});"""
        return [(0.02, flow([1], 3) + ";" + suspend),
                (0.26, flow([1], -1, 3) + ";fx.ring('article div.overflow-hidden.rounded-xl',null,'SIM suspended: nobody is called',2600)"),
                (0.50, flow([1, 3], 6) + ";await fx.click('article button','Try a network reconnect anyway')"),
                (0.62, "window.scrollBy({top:300,behavior:'smooth'})"),
                (0.72, "fx.ring('article pre',null,'409: the API refuses, and says why',3000)")]
    raise KeyError(name)


def encode(name: str, rec: Recorder, work: Path, length: float) -> Path:
    total = length + LEAD + TAIL
    out = work / f"{name}.mp4"
    filters = (f"[0:v]fps=30,scale={W}:{H}:flags=lanczos,pad=1920:1080:128:56:color=0xF7F7F4,"
               f"subtitles={name}.ass,format=yuv420p[v];[1:a]adelay={int(LEAD * 1000)}:all=1,apad[a]")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(rec.concat_file(total)),
                    "-i", f"{name}.mp3", "-filter_complex", filters, "-map", "[v]", "-map", "[a]", "-t", f"{total:.3f}",
                    "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-r", "30",
                    "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-ac", "2", str(out)], check=True, cwd=work)
    return out


async def main(base: str, out: Path, work: Path) -> None:
    work.mkdir(parents=True, exist_ok=True)
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(channel="msedge")
        context = await browser.new_context(viewport={"width": W, "height": H}, device_scale_factor=1)
        page = await context.new_page()
        cdp = await context.new_cdp_session(page)
        for name in RECORD_ORDER:
            _, chapter, criterion, text = SCENES[name]
            length, chunks = await narrate(name, text, work)
            write_ass(work / f"{name}.ass", chapter, criterion, chunks, length)
            cues = sorted(await play(name, page, base), key=lambda c: c[0])
            rec = Recorder(cdp, work / name)
            await rec.begin()
            await page.evaluate(NUDGE)
            start = time.monotonic()
            for at, cue in cues:
                await asyncio.sleep(max(0.0, at * length + LEAD - (time.monotonic() - start)))
                try:
                    await page.evaluate("async () => {" + cue + "}")
                except Exception as error:  # noqa: BLE001 - a missed effect must not lose the recording
                    print(f"  {name} cue at {at}: {str(error).splitlines()[0][:120]}", flush=True)
            await asyncio.sleep(max(0.0, length + LEAD + TAIL - (time.monotonic() - start)))
            await page.evaluate(NUDGE)
            await rec.end()
            encode(name, rec, work, length)
            total = length + LEAD + TAIL
            print(f"{name}: {total:.1f}s, {len(rec.frames)} frames ({len(rec.frames) / total:.0f} a second)", flush=True)
        await browser.close()
    ordered = sorted(SCENES, key=lambda n: SCENES[n][0])
    (work / "all.txt").write_text("\n".join(f"file '{n}.mp4'" for n in ordered), encoding="utf-8")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", "all.txt", "-c:v", "copy",
                    "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-c:a", "aac", "-b:a", "160k", "-ar", "48000",
                    "-movflags", "+faststart", str(out.resolve())], check=True, cwd=work)
    print("wrote", out)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", default="http://127.0.0.1:8000")
    parser.add_argument("--out", type=Path, default=Path("checkback-demo.mp4"))
    parser.add_argument("--work", type=Path, default=Path("video-work"))
    parser.add_argument("--voice", default=VOICE, help="any edge-tts voice, e.g. en-AU-NatashaNeural")
    args = parser.parse_args()
    VOICE = args.voice
    asyncio.run(main(args.base.rstrip("/"), args.out, args.work))
