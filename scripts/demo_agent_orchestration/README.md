# Agent orchestration demo

This folder contains a **minimal two-agent** demo:

- **Planner** proposes a JSON plan (`steps[]` of tool calls).
- **Orchestrator** validates the plan, then hands each step to the **Executor**.
- **Executor** must return the **exact** planned `step` object (proving a deliberate
  handoff) before the orchestrator runs the tool.

Tools are plain Python functions:

- `lookup_customer(customer_id)`
- `draft_reply(topic, tone)`

## Run (no API key)

```bash
python3 scripts/demo_agent_orchestration/orchestrate.py --mock
```

Optional task text:

```bash
python3 scripts/demo_agent_orchestration/orchestrate.py --mock "Your task here"
```

## Run (live LLM)

Requires `OPENAI_API_KEY`. Optional: `OPENAI_MODEL` (defaults to `gpt-4o-mini`).

```bash
export OPENAI_API_KEY="..."
python3 scripts/demo_agent_orchestration/orchestrate.py "Your task here"
```

## Sample run log (`--mock`)

This is a **proof artifact** captured from:

`python3 scripts/demo_agent_orchestration/orchestrate.py --mock`

```text
[orchestrator] task: Help customer c-1001 with a polite refund reply.
[orchestrator] mode: mock (no network)
[orchestrator] plan: {
  "steps": [
    {
      "args": {
        "customer_id": "c-1001"
      },
      "tool": "lookup_customer"
    },
    {
      "args": {
        "tone": "polite",
        "topic": "refund"
      },
      "tool": "draft_reply"
    }
  ]
}
[orchestrator] --- step 1/2 ---
[executor] rationale: mock handoff confirms planned step
[orchestrator] running tool: lookup_customer({'customer_id': 'c-1001'})
[tool] output: customer<c-1001>: name=Pat Example, tier=gold, last_order=2026-01-02
[orchestrator] --- step 2/2 ---
[executor] rationale: mock handoff confirms planned step
[orchestrator] running tool: draft_reply({'topic': 'refund', 'tone': 'polite'})
[tool] output: draft_reply[polite] re:refund: Thanks for reaching out — we can help with next steps.
[orchestrator] done. final tool results:
[
  {
    "output": "customer<c-1001>: name=Pat Example, tier=gold, last_order=2026-01-02",
    "step": {
      "args": {
        "customer_id": "c-1001"
      },
      "tool": "lookup_customer"
    }
  },
  {
    "output": "draft_reply[polite] re:refund: Thanks for reaching out — we can help with next steps.",
    "step": {
      "args": {
        "tone": "polite",
        "topic": "refund"
      },
      "tool": "draft_reply"
    }
  }
]
```

## Notes

- In **mock** mode, Planner/Executor responses are deterministic so CI and laptops
  can exercise the orchestration loop without network access.
- In **live** mode, the orchestrator **stops** if the Executor output does not
  match the planned step (guards against “helpful” tool drift).
