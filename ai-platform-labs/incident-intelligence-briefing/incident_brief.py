"""Create a concise incident brief from synthetic operational events."""

from __future__ import annotations

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path


def load_events(path: Path) -> list[dict[str, str]]:
    return json.loads(path.read_text())


def summarize(events: list[dict[str, str]]) -> str:
    services = Counter(event["service"] for event in events)
    severities = Counter(event["severity"] for event in events)
    actions = [event for event in events if event["type"] == "action"]
    signals_by_service: dict[str, list[str]] = defaultdict(list)
    for event in events:
        if event["type"] != "action":
            signals_by_service[event["service"]].append(event["message"])

    primary_service = services.most_common(1)[0][0]
    highest = "critical" if severities["critical"] else "warning" if severities["warning"] else "info"

    lines = [
        "# Incident Brief",
        "",
        f"Status: {'Active investigation' if highest == 'critical' else 'Monitoring'}",
        f"Primary service: {primary_service}",
        f"Highest severity: {highest}",
        "",
        "## Symptoms and Signals",
    ]
    for service, messages in signals_by_service.items():
        joined = "; ".join(messages)
        lines.append(f"- {service}: {joined}")

    lines.extend(["", "## Suspected Cause"])
    if any("GPU memory" in event["message"] for event in events):
        lines.append("- Scheduling pressure appears related to GPU memory availability and high-memory pending workloads.")
    if any("readiness probe" in event["message"] for event in events):
        lines.append("- Service latency may be connected to dependency timeouts and readiness probe failures.")

    lines.extend(["", "## Actions Taken"])
    for event in actions:
        lines.append(f"- {event['time']} - {event['message']}")

    lines.extend(
        [
            "",
            "## Open Risks",
            "- Additional high-memory jobs may remain unschedulable if capacity does not change.",
            "- Latency may return if the dependency timeout pattern is not fully resolved.",
            "",
            "## Recommended Follow-Ups",
            "1. Confirm whether pending jobs need request tuning, queue change, or capacity adjustment.",
            "2. Track p95 latency and readiness probe failures for the next release window.",
            "3. Share owner, next checkpoint, and impact summary with stakeholders.",
        ]
    )
    return "\n".join(lines)


def main() -> None:
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("data/synthetic_incident_events.json")
    print(summarize(load_events(path)))


if __name__ == "__main__":
    main()
