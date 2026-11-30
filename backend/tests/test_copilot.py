"""Recovery Copilot in rule-based mode (no API key): same tools, visible calls, drafts only."""
import asyncio

import pytest

from app import copilot
from app.main import World


@pytest.fixture(autouse=True)
def no_key(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_AUTH_TOKEN", raising=False)


def run(chapter: str, questions: list[str]) -> list[dict]:
    async def main():
        world = World(direct_webhook=True)
        await world.build()
        target = next(c["at"] for c in world.chapters if c["id"] == chapter)
        await world.fast_forward(target)
        answers = [await copilot.ask(world, q) for q in questions]
        await world.close()
        return answers
    return asyncio.run(main())


def test_copilot_explains_ken_and_lists_who_needs_people():
    briefing, ken, open_cases = run("ken", ["Give me a briefing", "Why is Ken on the list?", "Who is still unprotected?"])
    assert briefing["mode"] == "rules" and briefing["tool_calls"][0]["tool"] == "fleet_status"
    assert "Footscray 3011" in briefing["answer"]
    # Ken: the answer cites the Telstra signals that changed the decision.
    assert "not** explained" in ken["answer"] and "Location Retrieval" in ken["answer"]
    assert ken["tool_calls"][0] == {"tool": "get_case", "input": {"person": "Ken"}, "summary": ken["tool_calls"][0]["summary"]}
    assert "Ken" in open_cases["answer"]


def test_copilot_only_drafts_and_checks_the_network():
    draft, network = run("recovery", ["Draft a text to Arthur's daughter", "Is there an outage near Footscray right now?"])
    assert draft["drafts"] and draft["drafts"][0]["status"].startswith("draft")
    assert "Reply DONE" in draft["drafts"][0]["body"] and "04" not in draft["drafts"][0]["body"]
    assert network["tool_calls"][0]["tool"] == "check_network"
    assert "Network Availability" in network["answer"]
