# AI Infrastructure Triage Agent

A public-safe troubleshooting assistant that demonstrates how an AI helper can guide engineers through infrastructure triage without exposing private systems or logs.

## What It Shows

- Agent workflow design for infrastructure troubleshooting
- Intent classification from a natural-language engineer request
- Synthetic LSF-style job diagnostics, Kubernetes symptoms, and monitoring signals
- Context gathering and issue ranking
- Actionable next-step generation for engineers
- Public-safe design patterns for talking about private platform work

## Example

```bash
python triage_agent.py "why is job 48291 pending and the service timing out"
```

## Sample Output

The agent returns:

- detected intent
- relevant evidence
- likely causes
- recommended engineering actions
- escalation notes

## Why This Matters

Many infrastructure problems start with ambiguous symptoms: a pending job, a slow service, a noisy alert, or a vague request from an engineer. This project shows how to turn those signals into a structured troubleshooting workflow that is understandable, repeatable, and safe to share publicly.
