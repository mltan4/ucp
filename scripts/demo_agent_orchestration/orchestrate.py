#!/usr/bin/env python3
"""Minimal two-agent orchestration demo (Planner → Executor handoffs)."""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.request
from typing import Any, Callable

PLANNER_SYSTEM = """You are the Planner agent. Output ONLY JSON (no markdown).
Schema: {"steps":[{"tool":"lookup_customer"|"draft_reply","args":object},...]}
Rules:
- lookup_customer args: {"customer_id": string}
- draft_reply args: {"topic": string, "tone": string}
- Use 1–3 steps. Order matters."""

EXECUTOR_SYSTEM = """You are the Executor agent. Output ONLY JSON (no markdown).
Schema: {"rationale": string, "step": {"tool": string, "args": object}}
The "step" object MUST exactly match the current planned step you were given.
Do not add keys. Do not change values."""

TOOLS: dict[str, Callable[..., str]] = {}


def lookup_customer(customer_id: str) -> str:
  """Return a fake CRM row for demo purposes."""
  return (
    f"customer<{customer_id}>: name=Pat Example, "
    f"tier=gold, last_order=2026-01-02"
  )


def draft_reply(topic: str, tone: str) -> str:
  """Return a fake draft string for demo purposes."""
  return (
    f"draft_reply[{tone}] re:{topic}: "
    f"Thanks for reaching out — we can help with next steps."
  )


TOOLS["lookup_customer"] = lookup_customer
TOOLS["draft_reply"] = draft_reply


def _extract_json_object(text: str) -> str:
  """Return the outermost JSON object substring from model output."""
  start = text.find("{")
  end = text.rfind("}")
  if start == -1 or end == -1 or end <= start:
    msg = "Model output did not contain a JSON object."
    raise ValueError(msg)
  return text[start : end + 1]


def _validate_plan(plan: Any) -> list[dict[str, Any]]:
  if not isinstance(plan, dict):
    msg = "Plan must be a JSON object."
    raise TypeError(msg)
  steps = plan.get("steps")
  if not isinstance(steps, list) or not steps:
    msg = 'Plan must include a non-empty "steps" array.'
    raise ValueError(msg)
  for step in steps:
    if not isinstance(step, dict):
      msg = "Each step must be an object."
      raise TypeError(msg)
    tool = step.get("tool")
    args = step.get("args")
    if tool not in TOOLS or not isinstance(args, dict):
      msg = f"Invalid step: {step!r}"
      raise ValueError(msg)
  return steps


def _openai_chat(system: str, user: str) -> str:
  api_key = os.environ.get("OPENAI_API_KEY", "").strip()
  if not api_key:
    msg = "OPENAI_API_KEY is not set."
    raise OSError(msg)

  model = os.environ.get("OPENAI_MODEL", "gpt-4o-mini").strip()
  payload = {
    "model": model,
    "temperature": 0,
    "messages": [
      {"role": "system", "content": system},
      {"role": "user", "content": user},
    ],
  }
  req = urllib.request.Request(
    "https://api.openai.com/v1/chat/completions",
    data=json.dumps(payload).encode("utf-8"),
    headers={
      "Authorization": f"Bearer {api_key}",
      "Content-Type": "application/json",
    },
    method="POST",
  )
  try:
    with urllib.request.urlopen(req, timeout=60) as resp:
      data = json.loads(resp.read().decode("utf-8"))
  except urllib.error.HTTPError as exc:
    body = exc.read().decode("utf-8", errors="replace")
    msg = f"OpenAI HTTP error {exc.code}: {body}"
    raise RuntimeError(msg) from exc

  try:
    return str(data["choices"][0]["message"]["content"])
  except (KeyError, IndexError, TypeError) as exc:
    msg = f"Unexpected OpenAI response shape: {data!r}"
    raise RuntimeError(msg) from exc


def _mock_planner(_task: str) -> dict[str, Any]:
  return {
    "steps": [
      {"tool": "lookup_customer", "args": {"customer_id": "c-1001"}},
      {"tool": "draft_reply", "args": {"topic": "refund", "tone": "polite"}},
    ],
  }


def _mock_executor(step: dict[str, Any]) -> dict[str, Any]:
  return {"rationale": "mock handoff confirms planned step", "step": step}


def _json_stable(value: Any) -> Any:
  """Normalize JSON-like values for equality checks."""
  return json.loads(json.dumps(value, sort_keys=True))


def orchestrate(task: str, *, mock: bool) -> int:
  """Run planner, validate plan, executor per step, tools."""
  print("[orchestrator] task:", task)
  if mock:
    print("[orchestrator] mode: mock (no network)")
    plan = _mock_planner(task)
  else:
    print("[orchestrator] mode: live (OpenAI)")
    raw_plan = _openai_chat(
      PLANNER_SYSTEM,
      f"User task:\n{task}\n",
    )
    plan = json.loads(_extract_json_object(raw_plan))

  print("[orchestrator] plan:", json.dumps(plan, indent=2, sort_keys=True))
  steps = _validate_plan(plan)

  results: list[dict[str, Any]] = []
  for idx, step in enumerate(steps, start=1):
    print(f"[orchestrator] --- step {idx}/{len(steps)} ---")
    if mock:
      exe = _mock_executor(step)
    else:
      prior = json.dumps(results, indent=2, sort_keys=True)
      exe_user = (
        f"User task:\n{task}\n\n"
        f"Previous tool results (JSON):\n{prior}\n\n"
        f"Current planned step (JSON):\n{json.dumps(step, sort_keys=True)}\n"
      )
      raw_exe = _openai_chat(EXECUTOR_SYSTEM, exe_user)
      exe = json.loads(_extract_json_object(raw_exe))

    planned = _json_stable(step)
    executed = _json_stable(exe.get("step"))
    if executed != planned:
      print("[orchestrator] ERROR: executor step mismatch")
      print("planned:", json.dumps(planned, sort_keys=True))
      print("got:    ", json.dumps(executed, sort_keys=True))
      return 2

    tool = str(step["tool"])
    args = step["args"]
    print("[executor] rationale:", exe.get("rationale"))
    print(f"[orchestrator] running tool: {tool}({args})")
    out = TOOLS[tool](**args)
    print("[tool] output:", out)
    results.append({"step": step, "output": out})

  print("[orchestrator] done. final tool results:")
  print(json.dumps(results, indent=2, sort_keys=True))
  return 0


def main(argv: list[str]) -> int:
  parser = argparse.ArgumentParser(description=__doc__)
  parser.add_argument(
    "task",
    nargs="?",
    default="Help customer c-1001 with a polite refund reply.",
    help="Natural-language task for the Planner.",
  )
  parser.add_argument(
    "--mock",
    action="store_true",
    help="Run without OPENAI_API_KEY using deterministic agents.",
  )
  args = parser.parse_args(argv)
  return orchestrate(args.task, mock=bool(args.mock))


if __name__ == "__main__":
  raise SystemExit(main(sys.argv[1:]))
