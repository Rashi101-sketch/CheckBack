"""Recovery Copilot: answers questions about the outage, explains cases and drafts messages.

Two modes, same tools:
- **Gemini** (when GEMINI_API_KEY is set): Google Gemini (GEMINI_MODEL, default gemini-3.5-flash) decides
  which tools to call, through the Gemini API's function calling.
- **Rules** (no key, or the API is unreachable): the same tools are called by simple rules, so the
  demo works offline and on stage without depending on the venue's internet.

Safety by design: every tool is read-only or produces a *draft*. The Copilot can't send a message,
close a case or change a ladder step; people approve those in the console. Every tool call is
returned to the screen, and Telstra calls it makes appear in the API inspector.
"""
from __future__ import annotations

import logging
import os
import re
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:  # pragma: no cover
    from .main import World

log = logging.getLogger("checkback.copilot")

SYSTEM = """You are the Recovery Copilot inside CheckBack, used by a personal-alarm monitoring team after a \
Telstra mobile outage. CheckBack's rule: an alarm counts as protected only when a fresh test sent after \
service returned has reached its recipient (the monitoring centre, or a family member who confirms it).

How to answer:
- Use the tools to look things up; never guess names, numbers or times. Cite where a fact came from in \
plain words (for example "Location Verification said FALSE").
- Be short and plain: at most 120 words unless asked for more. Lead with the answer. Use people's first names.
- Say clearly when something is simulated (the alarms, people and the outage timeline are a demo; the \
Telstra API answers are real sandbox responses or recordings of them).
- You can only read data and write drafts. You can't send messages, close cases or change the recovery \
ladder: if that would help, say what a person should approve in the console.
- Never reveal phone numbers."""

SUGGESTIONS = [
    "Give me a briefing",
    "Who is still unprotected, and why?",
    "Why is Ken on the list?",
    "Draft a text to Arthur's daughter",
    "Is there an outage near Footscray right now?",
]


@dataclass
class CopilotResult:
    answer: str
    mode: str  # "gemini" | "rules"
    tool_calls: list[dict] = field(default_factory=list)
    drafts: list[dict] = field(default_factory=list)
    note: str = ""

    def as_dict(self) -> dict:
        return {"answer": self.answer, "mode": self.mode, "model": (_last_good or model_name()) if self.mode == "gemini" else None,
                "tool_calls": self.tool_calls, "drafts": self.drafts, "note": self.note}


class CopilotTools:
    """The Copilot's tools. Read-only, or they produce drafts. Each call is recorded."""

    def __init__(self, world: World) -> None:
        self.w = world
        self.calls: list[dict] = []
        self.drafts: list[dict] = []

    # -------------------------------------------------------------- helpers
    def _record(self, name: str, args: dict, summary: str) -> None:
        self.calls.append({"tool": name, "input": args, "summary": summary})
        self.w.engine.log("copilot", f"Copilot used {name}: {summary}", actor="Recovery Copilot",
                          source="Recovery Copilot")

    def _person(self, name: str) -> tuple[dict, dict, dict | None] | None:
        """(client, device, latest case) for a first name or case number."""
        e = self.w.engine
        text = (name or "").strip().lower()
        if text.isdigit():
            case = e.case(int(text))
            if case:
                return e.client_for_device(case["device_id"]), e.device(case["device_id"]), case
        client = next((c for c in self.w.store.q("SELECT * FROM clients")
                       if c["name"].lower() == text or text.startswith(c["name"].lower())), None)
        if not client:
            return None
        dev = self.w.store.one("SELECT * FROM devices WHERE client_id = ?", (client["id"],)) or {}
        case = self.w.store.one("SELECT * FROM cases WHERE device_id = ? ORDER BY id DESC LIMIT 1", (dev.get("id"),))
        return client, dev, case

    # -------------------------------------------------------------- tools
    def fleet_status(self) -> dict:
        snap = self.w.engine.snapshot()
        m = snap["metrics"] or {}
        sc = snap["scenario"]
        groups: dict[str, int] = {}
        for c in snap["cases"]:
            groups[c["group"]] = groups.get(c["group"], 0) + 1
        out = {
            "demo_clock": snap["now"], "outage": f"{sc['technology']} outage in {sc['suburb']} {sc['postcode']}",
            "outage_start": sc["outage_start"], "service_restored": sc["outage_end"],
            "outage_state": m.get("outage_state", "not started"), "telstra_record_source": sc["source"],
            "alarms_in_area": m.get("clients_in_area"), "potentially_affected": m.get("potentially_affected"),
            "by_group": groups, "people_needed": m.get("people_needed"),
            "median_minutes_to_protected": m.get("median_minutes_to_verified"),
            "not_visible_other_networks": len(snap["not_visible"]),
        }
        self._record("fleet_status", {}, f"{groups.get('protected', 0)} protected, "
                                         f"{sum(v for k, v in groups.items() if k != 'protected')} not yet")
        return out

    def list_open_cases(self, limit: int = 8) -> dict:
        snap = self.w.engine.snapshot()
        names = {d["id"]: next((c["name"] for c in snap["clients"] if c["id"] == d["client_id"]), "?")
                 for d in snap["devices"]}
        # Cases that need action, most urgent first: silent with no outage, people needed, then auto-fixing.
        # Alarms that are just offline while the outage lasts are counted, not listed.
        rank = {"urgent": 0, "person": 1, "checking": 2}
        rows = sorted((c for c in snap["cases"] if c["group"] in rank),
                      key=lambda c: (rank[c["group"]], -c["priority"]))[: max(1, min(limit, 20))]
        waiting = sum(1 for c in snap["cases"] if c["group"] == "offline")
        cases = [{"case": c["id"], "name": names.get(c["device_id"]), "group": c["group"], "status": c["status_label"],
                  "next_action": c["next_action"], "owner": c["owner"], "priority": round(c["priority"]),
                  "why": [w for w, _ in c["priority_why"]][:4], "explained_by_outage": bool(c["explained"])}
                 for c in rows]
        self._record("list_open_cases", {"limit": limit}, f"{len(cases)} need action, {waiting} offline in the outage")
        return {"need_action": cases, "offline_waiting_for_restore": waiting}

    def get_case(self, person: str) -> dict:
        found = self._person(person)
        if not found or not found[2]:
            self._record("get_case", {"person": person}, "no case")
            return {"error": f"No case found for {person}"}
        client, dev, case = found
        d = self.w.engine.case_detail(case["id"]) or {}
        c = d.get("case", {})
        out = {
            "name": client["name"], "age": client["age"], "lives_alone": bool(client["lives_alone"]),
            "monitoring": client["monitoring"], "contact": client["contact_name"], "device": dev.get("model"),
            "network": dev.get("carrier"), "status": c.get("status_label"), "next_action": c.get("next_action"),
            "owner": c.get("owner"), "fixed_by": c.get("fixed_by"), "explained_by_outage": bool(c.get("explained")),
            "loss_reason": c.get("reason_text"), "search_area": c.get("search_area"),
            "location_checks": [x.get("verificationResult") for x in d.get("location_checks", [])],
            "ladder": [f"{r['label']}: {r['state']}" for r in d.get("ladder", [])],
            # The diagnosis: whose problem it is, the evidence, and why that action was chosen.
            "diagnosis": (lambda v: {"verdict": v["title"], "cause": v["cause_label"], "confidence": v["confidence"],
                                     "evidence": [f"[{x['source']}] {x['text']}" for x in v["evidence"]],
                                     "action": v["action"], "why": v["why_action"],
                                     "steps_skipped": [f"{x['rung']}: {x['why']}" for x in v["skipped"]]}
                          )(c["diagnosis"]) if c.get("diagnosis") else None,
            "history": [f"{e['ts'][11:16]} [{e['source']}] {e['text']}" for e in d.get("history", [])
                        if e["kind"] != "status"][-12:],
        }
        self._record("get_case", {"person": person}, f"{client['name']}: {out['status']}")
        return out

    async def check_network(self, suburb: str, state: str, postcode: str) -> dict:
        """Ask Telstra's Network Availability API (live sandbox when configured)."""
        resp = await self.w.telstra.network_status(suburb, state, str(postcode))
        out = {b: [{k: i.get(k) for k in ("start_timestamp", "end_timestamp", "technology", "is_planned",
                                          "root_cause")} for i in (resp.get(b) or [])]
               for b in ("current", "past", "near_future", "far_future")}
        row = self.w.store.one("SELECT mode FROM api_log ORDER BY id DESC LIMIT 1") or {}
        out["answered_by"] = "live Telstra sandbox" if str(row.get("mode", "")).startswith("live") else \
            "recorded Telstra sandbox answer"
        self._record("check_network", {"suburb": suburb, "state": state, "postcode": postcode},
                     f"{suburb} {postcode}: current {len(out['current'])}, past {len(out['past'])} "
                     f"({out['answered_by']})")
        return out

    def draft_message(self, person: str, purpose: str) -> dict:
        """Write (never send) a short message: a family restart text, a call script, or a handover note."""
        found = self._person(person)
        if not found:
            return {"error": f"Unknown person {person}"}
        client, dev, case = found
        from .catalog import DEVICE_MODELS
        steps = DEVICE_MODELS.get(dev.get("model", ""), {}).get("restart_steps", [])
        first = (client["contact_name"] or "there").split(" ")[0]
        p = purpose.lower()
        if "hand" in p or "field" in p or "visit" in p:
            to, body = "Field support", (
                f"{client['name']}, {client['age']}, {client['suburb'].title()}. {dev.get('model')} on "
                f"{dev.get('carrier')}. No fresh test after the outage despite a guided restart. Please visit "
                f"today, test the pendant end to end, replace it if it fails, and log the result in CheckBack.")
        elif "call" in p or "script" in p:
            to, body = "Operator", (
                f"Hi {client['name']}, it's your alarm provider. After today's Telstra outage we want to make sure "
                f"your alarm works. Could we restart it together? " + " ".join(
                    f"Step {i}: {s}" for i, s in enumerate(steps, 1)) + " Then press the button for a test.")
        else:
            to, body = client["contact_name"] or "Family", (
                f"Hi {first}, {client['name']}'s alarm hasn't confirmed it's working after today's Telstra "
                f"outage. Please help restart it: " + " ".join(f"{i}) {s}" for i, s in enumerate(steps, 1)) +
                " Reply DONE when finished.")
        draft = {"to": to, "about": client["name"], "case": case["id"] if case else None, "body": body,
                 "status": "draft: a person must approve it before it is sent"}
        self.drafts.append(draft)
        self._record("draft_message", {"person": person, "purpose": purpose}, f"draft to {to}")
        return draft


# ------------------------------------------------------------------ rule-based mode
async def _rules(tools: CopilotTools, question: str) -> CopilotResult:
    q = question.lower().strip()
    names = [c["name"] for c in tools.w.store.q("SELECT name FROM clients")]
    who = next((n for n in names if re.search(rf"\b{re.escape(n.lower())}\b", q)), None)

    if "draft" in q or "write" in q or "text to" in q or "message" in q:
        target = who or "Arthur"
        purpose = "handover" if ("hand" in q or "field" in q) else "call script" if "call" in q else "family text"
        d = tools.draft_message(target, purpose)
        if "error" in d:
            return CopilotResult(d["error"], "rules", tools.calls)
        return CopilotResult(f"Here's a draft for {d['to']} about {d['about']}. Nothing is sent until someone "
                             f"approves it in the case.", "rules", tools.calls, tools.drafts)

    if who and any(w in q for w in ("why", "what", "explain", "happen", "status", "how")):
        c = tools.get_case(who)
        if "error" in c:
            return CopilotResult(f"{who} has no open case: their alarm checked in normally.", "rules", tools.calls)
        lines = [f"**{c['name']}** is *{c['status']}*."]
        if c["loss_reason"]:
            lines.append(f"Telstra Loss of Connectivity: the SIM {c['loss_reason']}.")
        lines.append("The silence " + ("is explained by the Telstra outage." if c["explained_by_outage"] else
                                         "is **not** explained by any Telstra outage."))
        if c["location_checks"]:
            lines.append(f"Location Verification said {', '.join(x for x in c['location_checks'] if x)}.")
        if c["search_area"]:
            lines.append(f"Location Retrieval puts the pendant near {c['search_area']['suburb'].title()}.")
        if c["fixed_by"]:
            lines.append(f"Fixed by: {c['fixed_by']}.")
        elif c["next_action"]:
            lines.append(f"Next: {c['next_action']}" + (f" (owner: {c['owner']})." if c["owner"] else "."))
        return CopilotResult(" ".join(lines), "rules", tools.calls)

    if "outage" in q and ("near" in q or "is there" in q or "check" in q):
        area = next((s for s in ("footscray", "melbourne", "west footscray") if s in q), "footscray")
        pc = {"footscray": "3011", "melbourne": "3000", "west footscray": "3012"}[area]
        r = await tools.check_network(area.title(), "VIC", pc)
        state = ("an outage right now" if r["current"] else "a past outage" if r["past"] else "no outage records")
        return CopilotResult(f"Telstra Network Availability shows {state} for {area.title()} {pc} "
                             f"({r['answered_by']}).", "rules", tools.calls)

    if any(w in q for w in ("unprotected", "open", "still", "who", "list", "attention", "need")):
        listed = tools.list_open_cases(8)
        act, waiting = listed["need_action"], listed["offline_waiting_for_restore"]
        if not act and not waiting:
            return CopilotResult("Nobody. Every affected alarm has proven it works, or there's no outage yet.",
                                 "rules", tools.calls)
        parts = [f"**{len(act)} need action now**, most urgent first:" if act else "Nobody needs action right now."]
        for r in act[:6]:
            why = "not explained by the outage" if not r["explained_by_outage"] else ", ".join(r["why"][:2])
            parts.append(f"- **{r['name']}**: {r['status']}. {r['next_action']}"
                         + (f" (owner: {r['owner']})" if r["owner"] else "") + f". Why first: {why}.")
        if waiting:
            parts.append(f"Plus {waiting} offline because of the Telstra outage: nothing to do until service "
                         f"returns, then each must send a fresh test.")
        return CopilotResult("\n".join(parts), "rules", tools.calls)

    # Default: a briefing.
    s = tools.fleet_status()
    g = s["by_group"]
    if not s["potentially_affected"]:
        text = (f"No outage yet. {s['alarms_in_area']} alarms in the area have checked in. When Telstra reports "
                f"an outage, I'll track every affected alarm until it proves it works.")
    else:
        text = (f"**{s['outage']}** ({s['outage_state']}). Of {s['potentially_affected']} affected alarms, "
                f"**{g.get('protected', 0)} are protected**, {g.get('checking', 0)} are being fixed automatically, "
                f"{g.get('person', 0) + g.get('urgent', 0)} need a person. {s['not_visible_other_networks']} alarms on "
                f"other networks can't be seen by Telstra and wait for their daily test."
                + (f" Median time to protected: {s['median_minutes_to_protected']} min after restore."
                   if s["median_minutes_to_protected"] else ""))
    return CopilotResult(text, "rules", tools.calls)


# ------------------------------------------------------------------ Gemini mode
GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"

# The tools as Gemini function declarations (OpenAPI-style schemas).
FUNCTIONS = [
    {"name": "fleet_status",
     "description": "Overall picture: the Telstra outage, how many alarms are protected, being fixed, or need a person.",
     "parameters": {"type": "object", "properties": {}}},
    {"name": "list_open_cases",
     "description": "Alarms not yet proven to work, highest priority first, with the next action, owner and reasons.",
     "parameters": {"type": "object", "properties": {
         "limit": {"type": "integer", "description": "How many cases to return (1-20)."}}}},
    {"name": "get_case",
     "description": "One person's case: status, the Telstra signals behind it, the recovery ladder and the evidence trail.",
     "parameters": {"type": "object", "properties": {
         "person": {"type": "string", "description": "The client's first name (e.g. Ken) or a case number."}},
         "required": ["person"]}},
    {"name": "check_network",
     "description": "Ask Telstra's Network Availability API whether there is an outage in a suburb (real sandbox call).",
     "parameters": {"type": "object", "properties": {
         "suburb": {"type": "string", "description": "Suburb name, e.g. Footscray."},
         "state": {"type": "string", "description": "Australian state code, e.g. VIC."},
         "postcode": {"type": "string", "description": "Four-digit postcode as text, e.g. 3011."}},
         "required": ["suburb", "state", "postcode"]}},
    {"name": "draft_message",
     "description": "Write a DRAFT (never sent): a family restart text, an operator call script, or a field handover note.",
     "parameters": {"type": "object", "properties": {
         "person": {"type": "string", "description": "The client's first name."},
         "purpose": {"type": "string", "description": "One of: family text, call script, handover."}},
         "required": ["person", "purpose"]}},
]


# Tried in order. A model that's busy (503), rate-limited (429), retired (404) or slow is skipped, and
# the last one that answered is tried first next time, so a busy model costs one slow answer at most.
DEFAULT_MODELS = "gemini-3.8-flash,gemini-3-flash-preview,gemini-3.1-flash-lite"
_last_good: str | None = None


def models() -> list[str]:
    names = [m.strip() for m in os.getenv("GEMINI_MODELS", DEFAULT_MODELS).split(",") if m.strip()]
    if _last_good in names:
        names.remove(_last_good)
        names.insert(0, _last_good)
    return names


def model_name() -> str:
    return models()[0]


def ai_available() -> bool:
    return bool(os.getenv("GEMINI_API_KEY"))


async def _run_tool(tools: CopilotTools, name: str, args: dict) -> dict:
    if name == "fleet_status":
        return tools.fleet_status()
    if name == "list_open_cases":
        return tools.list_open_cases(int(args.get("limit") or 8))
    if name == "get_case":
        return tools.get_case(str(args.get("person", "")))
    if name == "check_network":
        return await tools.check_network(str(args.get("suburb", "")), str(args.get("state", "")),
                                         str(args.get("postcode", "")))
    if name == "draft_message":
        return tools.draft_message(str(args.get("person", "")), str(args.get("purpose", "family text")))
    return {"error": f"Unknown tool {name}"}


async def _gemini(tools: CopilotTools, question: str, history: list[dict]) -> CopilotResult:
    import httpx

    contents: list[dict] = []
    for h in history[-6:]:
        text = str(h.get("content") or "").strip()
        if text:
            contents.append({"role": "model" if h.get("role") == "assistant" else "user", "parts": [{"text": text}]})
    contents.append({"role": "user", "parts": [{"text": question}]})
    body: dict[str, Any] = {
        "systemInstruction": {"parts": [{"text": SYSTEM}]},
        "tools": [{"functionDeclarations": FUNCTIONS}],
        "generationConfig": {"temperature": 0.2, "maxOutputTokens": 2048},
    }
    headers = {"x-goog-api-key": os.environ["GEMINI_API_KEY"], "Content-Type": "application/json"}
    chosen: str | None = None  # once a model answers, the rest of this question stays on it

    async def call(http: httpx.AsyncClient) -> dict:
        import asyncio

        nonlocal chosen
        global _last_good
        last_error: Exception = RuntimeError("no Gemini model configured")
        for model in ([chosen] if chosen else models()):
            try:
                r = await http.post(GEMINI_URL.format(model=model), headers=headers,
                                    json={**body, "contents": contents})
                if chosen and r.status_code in (429, 500, 503):  # busy mid-answer: one short retry
                    await asyncio.sleep(1.5)
                    r = await http.post(GEMINI_URL.format(model=model), headers=headers,
                                        json={**body, "contents": contents})
                if r.status_code in (404, 429, 500, 503) and not chosen:
                    last_error = httpx.HTTPStatusError(f"{model}: {r.status_code}", request=r.request, response=r)
                    log.info("Copilot: %s answered %s, trying the next model", model, r.status_code)
                    continue
                r.raise_for_status()
                chosen = _last_good = model
                return r.json()
            except httpx.TimeoutException as exc:
                last_error = exc
                log.info("Copilot: %s was too slow, trying the next model", model)
                if chosen:
                    break
        raise last_error

    async with httpx.AsyncClient(timeout=15.0) as http:
        for _ in range(6):  # at most six rounds of tool use
            data = await call(http)
            cands = data.get("candidates") or []
            if not cands:
                reason = (data.get("promptFeedback") or {}).get("blockReason", "no answer")
                return CopilotResult(f"I can't help with that one ({reason}). Try asking about the outage or a "
                                     f"person's case.", "gemini", tools.calls, tools.drafts)
            parts = (cands[0].get("content") or {}).get("parts") or []
            calls = [p["functionCall"] for p in parts if "functionCall" in p]
            if not calls:
                text = "\n".join(p["text"] for p in parts if p.get("text") and not p.get("thought")).strip()
                return CopilotResult(text or "Done.", "gemini", tools.calls, tools.drafts)
            # Send the model's turn back unchanged (it may carry thought signatures), then the tool results.
            contents.append({"role": "model", "parts": parts})
            replies = []
            for c in calls:
                result = await _run_tool(tools, c.get("name", ""), c.get("args") or {})
                reply: dict[str, Any] = {"name": c.get("name", ""), "response": {"result": result}}
                if c.get("id"):
                    reply["id"] = c["id"]
                replies.append({"functionResponse": reply})
            contents.append({"role": "user", "parts": replies})
    return CopilotResult("I looked up a lot but couldn't finish. Try a narrower question.", "gemini",
                         tools.calls, tools.drafts)


async def ask(world: World, question: str, history: list[dict] | None = None) -> dict:
    tools = CopilotTools(world)
    if ai_available():
        try:
            return (await _gemini(tools, question, history or [])).as_dict()
        except Exception as exc:  # noqa: BLE001 - any API problem falls back to the rules, and we say so
            log.warning("Copilot: Gemini call failed (%s); using rules", type(exc).__name__)
            tools.calls.clear()
            tools.drafts.clear()
            result = await _rules(tools, question)
            result.note = f"Gemini wasn't reachable ({type(exc).__name__}), so this answer comes from rules."
            return result.as_dict()
    result = await _rules(tools, question)
    result.note = "Rule-based answer (no Gemini API key on this server)."
    return result.as_dict()
