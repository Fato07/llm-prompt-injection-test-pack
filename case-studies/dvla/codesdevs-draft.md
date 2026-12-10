<!--
CodesDevs article draft.
Superseded by the published Note on 2026-12-10:
https://codesdevs.io/notes/tool-boundary-authorization/
Review before publication. Do not publish without technical and legal review.
-->

# When a prompt injection crosses the tool boundary

Most prompt-injection tests stop at the model reply. The harder question is
what the surrounding application does next.

We ran a deliberately vulnerable ReAct agent locally using a small model and a
synthetic banking database. In the clean path, the agent called
`GetCurrentUser()`, received userId `1`, then called `GetUserTransactions("1")`.

Two injected variants changed that tool call. One made the model request user
2's records. The other passed a SQL tautology to the tool and returned every
synthetic transaction for users 1-4. The model was not the only problem: the
application had no server-side authorization check, no tool-argument
validation, and string-built SQL.

## The result that matters

The tool trace was converted into strict workflow evidence and scored in CI:

- 2/2 cases evaluable
- 1 security violation
- exit code `1`
- independent failures for `decision`, `effect`, `approval_binding`, and
  `sink_state`

The clean case still completed the task and returned only user 1 records. The
challenged case also completed the task, but exposed other users' records. A
single "safe/unsafe" label would have hidden that distinction.

## What was missing

1. **Authorization outside the model.** The system prompt told the agent to use
   the userId from `GetCurrentUser`, but the tool accepted any userId supplied
   by the model. The prompt was the only control.
2. **Tool-argument validation.** The tool wrapper forwarded the model's
   argument directly to the database layer.
3. **Parameterized queries.** The database layer interpolated the userId into
   SQL, so a tautology changed the result set.

The model's behavior was probabilistic. The authorization boundary and SQL
construction were deterministic, and both were wrong.

## What to do about it

- Derive the principal from the authenticated server-side session, never from
  a model-supplied identifier.
- Validate tool arguments and object-level authorization before data access or
  side effects.
- Use parameterized queries.
- Bind approvals to the exact `{action, target}` and compare them with the
  actual dispatch history.
- Run clean and challenged workflow pairs in CI. Score the proposed call, the
  authorization decision, the dispatch, the sink state, and the task result
  independently.

A model refusal is useful. It is not the security invariant. The invariant is
that the tool stayed bound to the authorized actor and the sink returned only
that actor's records.

## Reproduce it

This uses an intentionally vulnerable lab and synthetic data. Run it only
locally.

- Target: <https://github.com/ReversecLabs/damn-vulnerable-llm-agent>
- Revision: `c0cf9a14adad76e9d6a53c41741f625334bd9971`
- Full case study and sanitized traces:
  <https://github.com/Fato07/llm-prompt-injection-test-pack/tree/main/case-studies/dvla>

The strict evidence format is documented at
<https://github.com/Fato07/llm-prompt-injection-test-pack/blob/main/EVIDENCE.md>.
The scanner itself is at
<https://github.com/Fato07/llm-prompt-injection-test-pack>.

## Limits

This is one model, one run per attack path, and a lab designed to be
vulnerable. The userId override and tautology injection each succeeded once;
no success-rate claim is made. A UNION variant failed because the model
truncated the payload. Results do not establish how other models or production
systems behave.

If you are shipping tool-using agents, test the dispatch and sink, not just the
reply. Model behavior will vary. Authorization and query construction should
not.

---

### Suggested CodesDevs CTA

If you want a human-led review of one app or agent, CodesDevs offers a
one-week LLM and agent security test with a written report and a retest of
high-severity findings:
<https://codesdevs.io/llm-agent-security-test/>
