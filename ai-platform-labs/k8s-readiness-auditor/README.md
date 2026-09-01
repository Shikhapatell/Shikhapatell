# Kubernetes Readiness Auditor

A lightweight CLI that checks Kubernetes manifests for platform-readiness gaps before launch.

## What It Checks

- Deployment replicas and rollout posture
- Readiness and liveness probes
- CPU and memory requests/limits
- Security context hardening
- Required ownership and environment labels
- Service selector alignment

## Example

```bash
python k8s_readiness_auditor.py samples/sample_app.yaml
python k8s_readiness_auditor.py samples/production_ready_app.yaml
```

## Sample Manifests

- `sample_app.yaml` intentionally includes launch-readiness gaps.
- `production_ready_app.yaml` shows the same service after readiness improvements.

## Why This Matters

Platform teams often need a fast way to explain whether a service is ready for shared infrastructure. This tool converts manifest details into a concise readiness report that engineers and technical program managers can use to track launch blockers.
