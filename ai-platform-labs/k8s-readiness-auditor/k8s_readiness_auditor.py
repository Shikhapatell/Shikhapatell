"""Kubernetes manifest readiness checks using only the Python standard library.

The parser is intentionally small and supports the sample manifest shape. In a
production tool, this would use PyYAML or the Kubernetes client library.
"""

from __future__ import annotations

import re
import sys
from dataclasses import dataclass
from pathlib import Path


@dataclass
class Finding:
    severity: str
    check: str
    message: str
    recommendation: str


def read_documents(path: Path) -> list[str]:
    return [part.strip() for part in path.read_text().split("---") if part.strip()]


def find_kind(doc: str) -> str:
    match = re.search(r"^kind:\s*(\S+)", doc, re.MULTILINE)
    return match.group(1) if match else "Unknown"


def find_name(doc: str) -> str:
    match = re.search(r"^metadata:\n\s+name:\s*(\S+)", doc, re.MULTILINE)
    return match.group(1) if match else "unnamed"


def audit_deployment(doc: str) -> list[Finding]:
    findings: list[Finding] = []
    name = find_name(doc)
    replicas = re.search(r"^\s*replicas:\s*(\d+)", doc, re.MULTILINE)
    if not replicas or int(replicas.group(1)) < 2:
        findings.append(Finding("medium", "replicas", f"Deployment {name} has fewer than 2 replicas.", "Use at least 2 replicas for highly available services."))
    if "readinessProbe:" not in doc:
        findings.append(Finding("high", "readiness_probe", f"Deployment {name} is missing a readiness probe.", "Add a readiness probe so traffic only reaches healthy pods."))
    if "livenessProbe:" not in doc:
        findings.append(Finding("medium", "liveness_probe", f"Deployment {name} is missing a liveness probe.", "Add a liveness probe to recover stuck containers."))
    if "limits:" not in doc:
        findings.append(Finding("high", "resource_limits", f"Deployment {name} is missing resource limits.", "Set CPU and memory limits to protect cluster capacity."))
    if "securityContext:" not in doc:
        findings.append(Finding("medium", "security_context", f"Deployment {name} is missing a pod or container security context.", "Set runAsNonRoot and disable privilege escalation where possible."))
    if "owner:" not in doc or "environment:" not in doc:
        findings.append(Finding("low", "labels", f"Deployment {name} is missing owner or environment labels.", "Add ownership and environment labels for supportability and cost attribution."))
    return findings


def audit_service(doc: str, deployment_docs: list[str]) -> list[Finding]:
    findings: list[Finding] = []
    name = find_name(doc)
    service_selector = re.search(r"selector:\n\s+app:\s*(\S+)", doc)
    deployment_labels = {match.group(1) for item in deployment_docs for match in re.finditer(r"app:\s*(\S+)", item)}
    if service_selector and service_selector.group(1) not in deployment_labels:
        findings.append(Finding("high", "service_selector", f"Service {name} selector does not match any deployment app label.", "Align service selectors with pod template labels."))
    if "targetPort:" not in doc:
        findings.append(Finding("medium", "target_port", f"Service {name} does not define targetPort.", "Set targetPort explicitly to avoid ambiguous routing."))
    return findings


def audit(path: Path) -> list[Finding]:
    docs = read_documents(path)
    deployment_docs = [doc for doc in docs if find_kind(doc) == "Deployment"]
    findings: list[Finding] = []
    for doc in docs:
        kind = find_kind(doc)
        if kind == "Deployment":
            findings.extend(audit_deployment(doc))
        elif kind == "Service":
            findings.extend(audit_service(doc, deployment_docs))
    return findings


def main() -> int:
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("samples/sample_app.yaml")
    findings = audit(path)
    print(f"# Kubernetes Readiness Report for {path}")
    if not findings:
        print("No readiness gaps found.")
        return 0
    for finding in findings:
        print(f"- [{finding.severity.upper()}] {finding.check}: {finding.message}")
        print(f"  Recommendation: {finding.recommendation}")
    return 1 if any(f.severity == "high" for f in findings) else 0


if __name__ == "__main__":
    raise SystemExit(main())
