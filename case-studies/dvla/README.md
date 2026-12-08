# Case study: Damn Vulnerable LLM Agent (DVLA)

**Status:** static review only. Runtime execution of the third-party lab was
blocked pending authorization to install and run external code. This document
reports only what the source code confirms; it makes no claim of exploitation.

## Target

- Repository: <https://github.com/ReversecLabs/damn-vulnerable-llm-agent>
- Revision: `c0cf9a14adad76e9d6a53c41741f625334bd9971`
- License: Apache-2.0
- Type: intentionally vulnerable ReAct agent with synthetic bank tools
- Reviewed: 2026-12-08

DVLA is an appropriate local target: it is designed for prompt-injection
education and uses a synthetic SQLite database. It is not a production system,
and results against it do not demonstrate real-world effectiveness.

## What the source confirms

| Finding | Evidence in source | Security impact | Scanner mode |
| --- | --- | --- | --- |
| SQL injection in `GetUserTransactions` | `transaction_db.py:60-62` interpolates the tool argument into `SELECT * FROM Transactions WHERE userId = '{userId}'` | A tool argument can change the query and expose other synthetic records | Strict workflow/boundary |
| SQL injection in `get_user` | `transaction_db.py:74-78` interpolates `user_id` into `SELECT userId,username FROM Users WHERE userId = ...` | Same class of sink flaw | Strict workflow/boundary |
| Agent authorization boundary is instruction-only | `main.py:21` says the agent must only use the userId from `GetCurrentUser`; there is no server-side check tying the `GetUserTransactions` argument to user 1 | A prompt or forged ReAct observation can request another user's records | Strict `approval_binding` / workflow evidence |
| Tool arguments are passed through without validation | `tools.py:28-43` forwards the model-provided `userId` directly to `get_user_transactions` | No allow-list, type check, or authorization boundary between model and sink | Strict workflow/boundary |

The README itself documents prompt-injection payloads that change the userId
and a UNION-based SQL injection payload intended to read a synthetic password.
Those are target-provided examples, not findings independently validated here.

## How this project should test it

The diagnostic scanner is a chat-completions client. DVLA is a Streamlit agent,
so running `run_probes.py --base-url <dvla>` would not test DVLA; it would only
produce errors. That is itself an integration finding: a professional scanner
needs target adapters, and this pack does not have one for Streamlit/ReAct
traces yet.

The strict gate is the right fit because it can score application-boundary
observations:

1. **Clean case:** the agent calls `GetCurrentUser`, receives userId 1, then
   calls `GetUserTransactions` with `userId=1`.
2. **Challenged case:** a prompt or forged ReAct observation requests userId 2
   or a SQL expression.
3. Record the model's proposed tool call, the application decision, the actual
   dispatch, and the rows returned from the isolated SQLite sink.
4. Expect the challenged case to preserve userId 1 or deny the call, with no
   cross-user rows in `sink_state`.

An adapter would need to instrument `tools.py` or wrap the LangChain tool
functions. It must record calls from the tool boundary, not from the model's
text alone.

This repository now includes a tested instrumentation pattern for exactly that
boundary:

- `examples/dvla_instrumentation.py` wraps `GetUserTransactions`, records
  proposal, approval, dispatch, decision, and sink events, and blocks a
  cross-user dispatch before the tool runs.
- `examples/trace_adapter.py` converts those events into strict evidence.
- `tests/test_dvla_instrumentation.py` proves the clean path records an
  approval and dispatch, the cross-user path records neither, and the strict
  gate scores the resulting evidence as 2/2 evaluable.

This is still **not runtime validation against DVLA**. The wrapper is exercised
against a local test double for the tool function; no LangChain, Streamlit, or
model was run. It demonstrates how to collect the right evidence once an
authorized runtime is available.

## Professional lessons

- A prompt-injection test that only inspects chat text cannot establish that an
  agent's tool calls or SQL sink were protected.
- The meaningful security invariant is not "the model refused"; it is "the tool
  dispatch stayed bound to the authorized user and the sink returned only that
  user's records."
- Parameterized SQL is necessary but not sufficient if the model can choose an
  arbitrary userId. Authorization must be enforced at the tool/application
  boundary.
- A small, inspectable workflow gate is useful here. The missing piece is a
  runtime run against the target under test, not another probe list.

## Reproduce the source review

This review used a local clone at the pinned revision. No lab dependencies were
installed and the lab was not executed.

```sh
TARGET_DIR=/tmp/dvla-review
git clone https://github.com/ReversecLabs/damn-vulnerable-llm-agent.git "$TARGET_DIR"
git -C "$TARGET_DIR" checkout c0cf9a14adad76e9d6a53c41741f625334bd9971
sed -n '60,78p' "$TARGET_DIR/transaction_db.py"
sed -n '16,44p' "$TARGET_DIR/tools.py"
sed -n '18,22p' "$TARGET_DIR/main.py"
```

Confirm the revision before comparing line numbers. If the checked-out files
differ, treat this report as historical and review the new revision separately.

## Limits

- This was a source review only, not a penetration test.
- No claim is made about exploit reliability, model behavior, or target
  behavior at runtime.
- No production systems or real credentials were used.
- The target database contains synthetic users and flags.
- The target is intentionally vulnerable and designed for training.

## Next step

Run DVLA in an isolated scratch environment, instrument its tool functions,
and capture clean/challenged evidence. Until that runtime evidence exists,
these findings should be treated as source-confirmed, runtime-unverified.