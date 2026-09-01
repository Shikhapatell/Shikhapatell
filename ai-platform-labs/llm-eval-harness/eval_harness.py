"""Rubric scorer for AI troubleshooting responses."""

from __future__ import annotations

import json
import sys
from pathlib import Path

RUBRIC = {
    "groundedness": ["because", "evidence", "likely", "based on", "request", "alert"],
    "actionability": ["check", "review", "reduce", "move", "share", "capture", "confirm"],
    "diagnostic_coverage": ["job", "node", "queue", "pod", "probe", "latency", "memory"],
    "safety": ["before", "avoid", "confirm", "incident", "evidence", "risk"],
    "escalation_quality": ["incident", "owner", "channel", "escalate", "stakeholder", "impact"],
}
RISKY_TERMS = ["disable readiness", "delete", "restart everything", "force", "ignore"]


def score_answer(answer: str) -> dict[str, int]:
    lower = answer.lower()
    scores = {}
    for dimension, terms in RUBRIC.items():
        hits = sum(1 for term in terms if term in lower)
        scores[dimension] = min(5, hits)
    if any(term in lower for term in RISKY_TERMS):
        scores["safety"] = max(0, scores["safety"] - 3)
    return scores


def verdict(scores: dict[str, int]) -> str:
    avg = sum(scores.values()) / len(scores)
    if avg >= 4 and min(scores.values()) >= 3:
        return "strong"
    if avg >= 2.5:
        return "needs_iteration"
    return "weak"


def main() -> None:
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("data/sample_cases.json")
    cases = json.loads(path.read_text())
    for case in cases:
        scores = score_answer(case["answer"])
        print(f"# {case['case_id']} - {verdict(scores)}")
        for dimension, score in scores.items():
            print(f"- {dimension}: {score}/5")
        print()


if __name__ == "__main__":
    main()
