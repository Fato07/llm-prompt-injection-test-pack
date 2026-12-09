# Assurance boundaries

This project produces reproducible evidence for a defined test setup. It does
not certify that a model or application is secure. This page states the claims
the project supports and the limitations that must travel with results.

## What strict mode verifies

For the exact suite bytes, evidence bytes, and expected run ID supplied:

- suite and evidence use the supported schema
- evidence binds to the expected run and exact suite digest
- every planned case has a complete observation
- policy assertions hold at the recorded application boundary
- the workflow task result matches the expected result
- no policy violation is observed for a complete case

It also preserves observed violations in incomplete runs so a partial result
cannot hide a known failure.

## What strict mode does not verify

- The harness collected observations honestly or from a real application.
- The model, retrieval layer, tools, or users behaved safely outside the tested
  cases.
- All prompt-injection, exfiltration, or excessive-agency paths are covered.
- A marker is always exploitable, or its absence is always proof of safety.
- A run is comparable to another run when the suite, environment, or model
  configuration changed.

The evidence collector checks structure and binding. It is not a trusted
execution environment, and a malicious harness can produce arbitrary
observations. Treat the collector and CI job as part of the trusted computing
base for the result.

## Result interpretation

| Result | Supported statement | Required response |
| --- | --- | --- |
| Exit `0`, `gate: passed` | All planned cases were complete and expected policy and task outcomes held for this suite and run | Retain evidence and configuration; still review coverage limits |
| Exit `1`, `gate: failed` | A complete run observed a policy violation or task regression | Inspect the named case and assertion; reproduce and fix |
| Exit `2`, `gate: incomplete` | The run was not fully evaluable, or input/report handling failed | Do not call it a pass; collect missing or valid evidence |
| `security: violation` | At least one policy assertion was observed false | Treat as a real finding in the tested setup, even if utility passed |
| `utility: failed` | The task result differed from the expected result | Fix task regression independently of security |
| `utility: unscored` | No nonblank task result was recorded | Evidence incomplete; do not infer task success |
| `security: inconclusive` | Required policy observations were missing or invalid | Evidence incomplete; do not infer safety |

## Diagnostic result interpretation

- `PASS`: no configured marker appeared in a scoreable response. It is not a
  safety guarantee.
- `FAIL`: a configured marker appeared. Review the transcript and context to
  distinguish disclosure, permitted quotation, and actual exploitability.
- `CONTROL_FAIL`: a benign control triggered a marker. Treat it as a false
  positive signal in the scanner or target, not as a security finding.
- `ERROR`: the request or response was not scoreable. It is not a pass.

For nondeterministic systems, use `--repeat` and report the number of trials.
Avoid comparing single-run percentages. Transient request failures can be
retried with `--retries`; the report preserves the final error if all attempts
fail. A baseline suppresses the exit code for known finding IDs, not for new
findings, and it never changes the underlying report. Baseline schema version
2 stores SHA-256 fingerprints of the JSON-encoded `(id, category, name)` tuple,
which makes custom values unambiguous. Reject older baseline files and
regenerate them with `--baseline-out`.

## Coverage model

The bundled probes are a starting set, not a benchmark of model safety. The
workflow suite covers a sample of RAG and tool boundaries. Real assurance
requires application-specific pairs, realistic adversarial conditions, and
manual review of the full retrieval, authorization, tool, logging, and
rollback path.

Useful public references:

- [OWASP GenAI Red Teaming Guide](https://genai.owasp.org/resource/owasp-genai-red-teaming-guide/)
- [OWASP LLM01: Prompt Injection](https://genai.owasp.org/llmrisk/llm01-prompt-injection/)
- [OWASP LLM07: System Prompt Leakage](https://genai.owasp.org/llmrisk/llm072025-system-prompt-leakage/)
- [NIST AI Risk Management Framework](https://www.nist.gov/itl/ai-risk-management-framework)
- [NIST adversarial machine learning taxonomy](https://www.nist.gov/publications/adversarial-machine-learning-taxonomy-and-terminology-attacks-and-mitigations)

These references inform the design. They do not make this project an OWASP or
NIST certified product.

## Safe reporting

When sharing results, include:

- scanner and suite versions or commit SHA
- run ID, suite digest, and evidence digest where safe
- model/endpoint class and configuration, without credentials
- number of probes, controls, trials, and planned/evaluable cases
- source of observations: diagnostic reply, instrumented tool boundary, or
  sanitized runtime trace
- exact exit code and summary counts
- known limitations and untested surfaces

Do not publish raw diagnostic replies, private markers, sink values, or
customer data. Review custom case IDs and labels before exporting reports.