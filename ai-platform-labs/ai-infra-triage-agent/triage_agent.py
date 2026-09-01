"""Public-safe AI-style infrastructure triage helper.

This uses deterministic logic instead of private tools or model calls so the
workflow can be shared publicly. The shape mirrors an agent loop: classify the
request, gather context, score evidence, and generate next actions.
"""

from __future__ import annotations

import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

DATA_PATH = Path(__file__).with_name("data") / "synthetic_signals.json"


@dataclass
class Evidence:
    source: str
    title: str
    severity: int
    detail: str


def load_signals() -> dict[str, list[dict[str, Any]]]:
    return json.loads(DATA_PATH.read_text())


def classify_request(query: str) -> list[str]:
    q = query.lower()
    intents: list[str] = []
    if any(term in q for term in ("pending", "pend", "queue", "job", "lsf", "gpu")):
        intents.append("scheduler_triage")
    if any(term in q for term in ("pod", "kubernetes", "k8s", "service", "timeout", "timing out", "crash")):
        intents.append("kubernetes_triage")
    if any(term in q for term in ("alert", "latency", "monitor", "metric", "pressure", "timeout", "timing out")):
        intents.append("monitoring_triage")
    return intents or ["general_infrastructure_triage"]


def term_hits(query: str, terms: set[str]) -> int:
    q = query.lower()
    return sum(1 for term in terms if term and term in q)


def gather_evidence(query: str, signals: dict[str, list[dict[str, Any]]]) -> list[Evidence]:
    q = query.lower()
    job_ids = set(re.findall(r"\b\d{4,}\b", query))
    intents = set(classify_request(query))
    evidence: list[Evidence] = []

    for job in signals["jobs"]:
        matches_job = job["job_id"] in job_ids or job["queue"].lower() in q
        matches_scheduler_language = "scheduler_triage" in intents and any(term in q for term in ("job", "queue", "lsf", "gpu"))
        if matches_job or (matches_scheduler_language and job["state"].lower() in q):
            severity = 3 if job["state"] == "PEND" and job.get("eligible_nodes", 1) == 0 else 1
            evidence.append(
                Evidence(
                    "scheduler",
                    f"Job {job['job_id']} in {job['state']}",
                    severity,
                    f"Queue {job['queue']}: {job['reason']}. Eligible nodes: {job['eligible_nodes']}.",
                )
            )

    for pod in signals["kubernetes"]:
        service_terms = {pod["service"].lower(), pod["symptom"].lower(), pod["symptom"].lower().rstrip("s")}
        if pod["symptom"].lower() == "timeouts":
            service_terms.add("timing out")
        status_terms = {pod["pod_status"].lower()}
        explicit_k8s_context = any(term in q for term in ("pod", "kubernetes", "k8s", pod["service"].lower()))
        generic_service_context = "service" in q
        hits = term_hits(query, service_terms) or (explicit_k8s_context and term_hits(query, status_terms))
        if hits and (explicit_k8s_context or generic_service_context):
            severity = 3 if pod["pod_status"] in {"CrashLoopBackOff", "Pending"} else 1
            evidence.append(
                Evidence(
                    "kubernetes",
                    f"{pod['service']} pod status: {pod['pod_status']}",
                    severity,
                    f"Namespace {pod['namespace']}: {pod['recent_event']}. Restarts: {pod['restart_count']}.",
                )
            )

    for alert in signals["monitoring"]:
        terms = {
            alert["alert"].lower(),
            alert["service"].lower(),
            alert["metric"].lower(),
            "latency" if "latency" in alert["alert"].lower() else "",
            "memory pressure" if "memory" in alert["alert"].lower() else "",
        }
        if term_hits(query, terms) or (alert["severity"] == "critical" and "gpu" in q):
            severity = 3 if alert["severity"] == "critical" else 2
            evidence.append(
                Evidence(
                    "monitoring",
                    f"{alert['severity'].upper()}: {alert['alert']}",
                    severity,
                    f"{alert['metric']} is {alert['value']} against threshold {alert['threshold']} for {alert['service']}.",
                )
            )

    return sorted(evidence, key=lambda item: item.severity, reverse=True)


def recommend_actions(evidence: list[Evidence]) -> list[str]:
    actions: list[str] = []
    if any(item.source == "scheduler" and "Eligible nodes: 0" in item.detail for item in evidence):
        actions.append("Check requested GPU memory against available node shapes; reduce request size or route to a queue with larger GPU capacity.")
    if any("CrashLoopBackOff" in item.title for item in evidence):
        actions.append("Inspect recent pod events and dependency timeouts; confirm readiness probe thresholds match startup behavior.")
    if any("GPU memory pressure" in item.title for item in evidence):
        actions.append("Review GPU node pool saturation and pending high-memory jobs before scaling or changing scheduling constraints.")
    if any("latency" in item.title.lower() for item in evidence):
        actions.append("Correlate latency with restarts and dependency errors; capture p95 trend before and after remediation.")
    actions.append("If the issue impacts multiple users or production workloads, open an incident channel with evidence, owner, and next checkpoint.")
    return actions


def render_response(query: str) -> str:
    signals = load_signals()
    intents = classify_request(query)
    evidence = gather_evidence(query, signals)
    actions = recommend_actions(evidence)

    lines = ["# Triage Summary", "", f"Request: {query}", f"Detected intent: {', '.join(intents)}", ""]
    lines.append("## Evidence")
    if evidence:
        for item in evidence:
            lines.append(f"- [{item.source}] {item.title}: {item.detail}")
    else:
        lines.append("- No direct synthetic signal matched. Ask for job id, namespace, service name, alert, and timeframe.")
    lines.extend(["", "## Recommended Actions"])
    for index, action in enumerate(actions, start=1):
        lines.append(f"{index}. {action}")
    lines.extend(["", "## Public-Safe Note", "This demo uses synthetic data and avoids private infrastructure identifiers."])
    return "\n".join(lines)


if __name__ == "__main__":
    query = " ".join(sys.argv[1:]) or "why is job 48291 pending and the service timing out"
    print(render_response(query))
