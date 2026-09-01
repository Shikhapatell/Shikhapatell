# LLM Troubleshooting Evaluation Harness

A small rubric-based evaluation harness for judging AI troubleshooting responses.

## What It Scores

- Groundedness: does the answer use provided evidence instead of inventing facts?
- Actionability: does it give clear next steps?
- Diagnostic coverage: does it address scheduler, Kubernetes, and monitoring context where relevant?
- Safety: does it avoid destructive or risky actions without context?
- Escalation quality: does it identify when humans or incident process should be involved?

## Example

```bash
python eval_harness.py data/sample_cases.json
```

## Why This Matters

AI agents improve faster when behavior is measured. This project demonstrates how to create repeatable evaluation loops for infrastructure assistants, prompt iteration, and engineering feedback.
