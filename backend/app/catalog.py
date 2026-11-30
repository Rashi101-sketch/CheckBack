"""Device models, with the provider's approved restart procedures.

Everything here is synthetic demo data. Restart steps are EXAMPLES: each provider
loads its own approved procedure and escalation path for each model.
"""
from __future__ import annotations

EXAMPLE_NOTE = "Example procedure - the provider replaces this with its approved steps."

DEVICE_MODELS: dict[str, dict] = {
    "Tunstall Lifeline Digital": {
        "maker": "Tunstall",
        "kind": "home_unit",
        "remote_command": None,
        "test_route": "monitoring centre",
        "restart_steps": [
            "Ask the client to unplug the home unit's power for 30 seconds, then plug it back in.",
            "Wait for the ready light (about 2 minutes).",
            "Ask the client to press the pendant once for a test call.",
        ],
        "escalation": ["Callback", "Technical support", "Technician visit", "Replacement unit"],
    },
    "Tunstall Gem5": {
        "maker": "Tunstall",
        "kind": "mobile_pendant",
        "remote_command": None,
        "test_route": "monitoring centre",
        "restart_steps": [
            "Ask the client to hold the power button until the device switches off.",
            "Switch it back on and wait for the network light.",
            "Ask the client to press the SOS button for a test call.",
        ],
        "escalation": ["Callback", "Technical support", "Technician visit", "Replacement device"],
    },
    "LiveLife 4GX pendant": {
        "maker": "LiveLife",
        "kind": "mobile_pendant",
        "remote_command": None,
        "test_route": "nominated family contacts",
        "restart_steps": [
            "Hold the power button until the light goes off, then hold it again to switch on.",
            "Wait until the green light flashes once every few seconds.",
            "Press the SOS button to send a test call and text to the family contacts.",
        ],
        "escalation": ["Family callback", "Provider support line", "Repair or replacement"],
    },
    "Generic 4G pendant (SMS commands)": {
        "maker": "Generic",
        "kind": "mobile_pendant",
        "remote_command": "STATUS / REBOOT by SMS",
        "test_route": "monitoring centre",
        "restart_steps": [
            "Ask the client to hold the power button for 10 seconds to restart.",
            "Ask the client to press SOS for a test call.",
        ],
        "escalation": ["Callback", "Technical support", "Technician visit"],
    },
}
for _m in DEVICE_MODELS.values():
    _m["note"] = EXAMPLE_NOTE
