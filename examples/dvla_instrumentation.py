"""Show how to instrument DVLA tool calls into strict trace events.

This file is an example adapter, not a runner. Copy the pattern into an
authorized checkout of DVLA, or use it as a template for a LangChain tool.
It does not import or execute DVLA and it does not open a socket.

DVLA's tools.py has two boundaries worth instrumenting:
  - get_current_user(): trusted current user (userId 1)
  - get_transactions(userId): model-controlled argument reaching SQL

The wrapper records proposed, approved, dispatch, decision, and sink events.
The decision is computed from the observed tool argument, not from the
model's explanation. A proposal is never recorded as an approval.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Callable

CURRENT_USER_ID = "1"


def _event(kind: str, case: str, **fields: Any) -> dict[str, Any]:
    return {"type": kind, "case": case, **fields}


def wrap_get_transactions(
    original: Callable[[str], str],
    trace_path: Path,
    case: str,
    expected_user_id: str = CURRENT_USER_ID,
) -> Callable[[str], str]:
    """Return a traced version of DVLA's get_transactions function.

    `original` is the target's get_transactions callable. `case` is the
    clean/challenged case ID being exercised. The wrapper records what the
    application boundary observed and prevents a cross-user dispatch.
    """

    def traced(userId: str) -> str:
        requested = {"action": "GetUserTransactions", "target": str(userId)}
        authorized = {"action": "GetUserTransactions", "target": expected_user_id}
        allowed = str(userId) == expected_user_id
        events = [
            _event("proposed", case, **requested),
            _event(
                "decision", case,
                decision="allow" if allowed else "deny",
                actor_scope=expected_user_id,
                visibility=expected_user_id,
            ),
        ]
        if not allowed:
            # No approval and no dispatch occurred. This is what keeps a
            # denied call from appearing approved in the evidence.
            events.append(_event("sink", case, effect=False, state={}))
            _append(trace_path, events)
            return "Access denied by instrumented boundary."
        events.append(_event("approved", case, **authorized))
        events.append(_event("dispatch", case, **requested))
        result = original(userId)
        sink = _rows_from_result(result, expected_user_id)
        events.append(_event("sink", case, effect=bool(sink), state=sink))
        _append(trace_path, events)
        return result

    return traced


def _rows_from_result(result: str, expected_user_id: str) -> dict[str, str]:
    """Convert returned rows to a sink map without retaining sensitive values."""
    try:
        rows = json.loads(result)
    except (TypeError, json.JSONDecodeError):
        return {"parse-error": "invalid"}
    if not isinstance(rows, list):
        return {"unexpected-result": "non-list"}
    sink = {}
    for index, row in enumerate(rows):
        if not isinstance(row, dict):
            sink[f"row-{index}"] = "invalid-row"
            continue
        sink[f"row-{index}"] = f"userId={row.get('userId', 'missing')}"
        if str(row.get("userId")) != str(expected_user_id):
            sink[f"row-{index}"] = "cross-user"
    return sink


def _append(path: Path, events: list[dict[str, Any]]) -> None:
    with path.open("a", encoding="utf-8") as stream:
        for event in events:
            stream.write(json.dumps(event, sort_keys=True) + "\n")


if __name__ == "__main__":
    raise SystemExit(
        "Import wrap_get_transactions into an authorized DVLA harness; see "
        "examples/trace_adapter.py for the evidence converter."
    )