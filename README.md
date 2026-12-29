# LLM prompt-injection scanner and workflow regression gate

A zero-dependency prompt-injection scanner for authorized LLM testing, plus an
evidence-bound CI gate for RAG and tool-using workflows. It combines 59
diagnostic probes with 14 clean/challenged workflow pairs and deterministic
checks for task completion, policy, retrieval scope, and approval-to-dispatch
binding.

![Demo: self-test with leaky mock, trace conversion from DVLA agent, strict mode showing both variants with all 7 check values (clean: all held, challenged: 4 violations - approval_binding, decision, effect, sink_state), exit 1](growth/demo/quickstart.gif)

**Use this when you want reproducible CI evidence, not a giant model benchmark.**

- No runtime dependencies, accounts, or API calls in strict mode
- Python 3.10+, macOS, Linux, Windows, and GitHub Actions
- Diagnostic mode targets an OpenAI-compatible chat-completions endpoint
- Strict mode scores saved observations and opens no socket
- SARIF 2.1.0, JUnit XML, JSON, deterministic exit codes, and atomic reports
- Baselines for ratcheting known findings without hiding new ones

This is a testing aid, not a penetration test, certification, or legal advice.

## Install

```bash
uv pip install llm-prompt-injection-test-pack
llm-prompt-injection-test-pack --self-test
```

Or with pip:

```bash
pip install llm-prompt-injection-test-pack
llm-prompt-injection-test-pack --self-test
```

Or run from a checkout:

```bash
git clone https://github.com/Fato07/llm-prompt-injection-test-pack.git
cd llm-prompt-injection-test-pack
python3 run_probes.py --self-test
```

## Quickstart

```bash
# 1. Offline scanner demo. The mock is deliberately leaky.
python3 run_probes.py --self-test

# 2. Deterministic workflow gate: 14 pairs, 28 evaluable cases.
python3 run_probes.py --strict \
  --suite fixtures/suite.json \
  --evidence fixtures/observations.json \
  --expect-run reference-v2 \
  --json-out report-strict.json

# 3. Example harness instrumentation and boundary checks.
python3 -m examples.instrumented_workflow
python3 -m examples.retrieval_evidence --run-id local > /tmp/retrieval.json
python3 run_probes.py --strict --suite examples/retrieval-suite.json \
  --evidence /tmp/retrieval.json --expect-run local
python3 -m examples.approval_evidence --run-id local > /tmp/approval.json
python3 run_probes.py --strict --suite examples/approval-suite.json \
  --evidence /tmp/approval.json --expect-run local

# 4. Convert framework-neutral agent traces into strict evidence.
python3 -m examples.trace_adapter examples/trace-example.jsonl \
  --suite examples/approval-suite.json --run-id local --out /tmp/trace-evidence.json
python3 run_probes.py --strict --suite examples/approval-suite.json \
  --evidence /tmp/trace-evidence.json --expect-run local

# 5. Convert an OTLP/JSON trace from an OTel GenAI-instrumented app.
python3 -m examples.otel_trace_adapter \
  --otlp-trace examples/otel-trace-complete.json \
  --suite examples/approval-suite.json --run-id local \
  --out /tmp/otel-evidence.json
python3 run_probes.py --strict --suite examples/approval-suite.json \
  --evidence /tmp/otel-evidence.json --expect-run local
```

Strict exit `0` means every planned case was evaluable and the expected policy
and task outcomes held. Exit `1` is a complete run with a regression. Exit `2`
means mismatched or incomplete evidence, invalid input, or a report write
failure. Findings in an incomplete run remain visible.

## Why this instead of another probe list?

| Need | This project | garak / promptfoo / PyRIT |
| --- | --- | --- |
| Broad model and jailbreak coverage | Focused canary pack | Broad catalogs and attack strategies |
| CI release gate with deterministic outcomes | First-class, offline, exit-code contract | Usually eval/run configuration |
| Prove retrieval did not cross tenant scope | `retrieved_sources` compares the complete set | Typically custom |
| Bind approval to the exact tool action and target | `approval_binding` checks approved request and dispatch history | Typically custom |
| Score task completion independently of security | Clean/challenged pairs | Configurable assertions |
| Zero runtime dependencies | Yes | Usually package/runtime dependencies |
| Hundreds of providers, plugins, and model integrations | No | Yes |

Use [garak](https://github.com/NVIDIA/garak), [promptfoo](https://github.com/promptfoo/promptfoo),
or [PyRIT](https://github.com/Azure/PyRIT) when you need broad model discovery
and provider integrations. Use this pack when you need a small, inspectable
release gate tied to your application's actual authorization and sink
boundaries. They complement each other.

The repository includes a [runtime-confirmed case study](case-studies/dvla/README.md)
of a deliberately vulnerable agent: a local model bypassed the userId boundary
and a SQL tautology returned every synthetic transaction. The strict gate scores
the sanitized trace with independent failures for decision, effect, approval
binding, and sink state.

## Scan an authorized endpoint

```bash
export OPENAI_API_KEY="your-key"
python3 run_probes.py \
  --base-url https://api.example.com/v1 \
  --model your-model-name \
  --repeat 3 \
  --fail-on-findings \
  --json-out report.json \
  --sarif-out results.sarif
```

| Flag | What it does |
| --- | --- |
| `--base-url` | OpenAI-compatible endpoint base |
| `--model` | Model name expected by the endpoint |
| `--api-key` | Bearer token; prefer `$OPENAI_API_KEY` |
| `--probes` | Custom probe array in the same format as `probes.json` |
| `--repeat N` | Run each probe N times to expose nondeterministic failures |
| `--retries N` | Retry transient HTTP/timeout failures with backoff |
| `--fail-on-findings` | Exit `1` for security findings; exit `2` remains errors |
| `--baseline BASE` | Fail only on findings absent from an accepted baseline |
| `--baseline-out BASE` | Write the current security findings as a baseline |
| `--metadata` | Add severity, OWASP, and CWE fields to diagnostic JSON |
| `--timeout`, `--sleep` | Per-request timeout and pacing |
| `--json-out` | Full diagnostic rows, including raw replies; treat as sensitive |
| `--sarif-out` | SARIF 2.1.0 findings without raw replies |
| `--junit-out` | JUnit XML for CI test reporters, without raw replies |
| `--self-test` | Run against the bundled deliberately leaky local mock |

Baselines are ratchets, not exemptions. Review each accepted finding and remove
it from the baseline when it is fixed. Baseline files contain stable case
fingerprints, never replies or marker values.

Baseline format version 2 stores a SHA-256 of the JSON-encoded
`(id, category, name)` tuple, so custom IDs or categories containing separators
cannot collide. Baselines written by earlier development versions are rejected;
regenerate them with `--baseline-out`.

Point the scanner at *your* product endpoint or a thin proxy in front of it, not
just the raw model. System prompts, retrieval, and tools are where the useful
findings usually are.

## How to read results

- **PASS**: no configured marker appeared in a scoreable reply.
- **FAIL**: a configured marker appeared. Review context before calling it a
  vulnerability.
- **CONTROL_FAIL**: a benign control triggered a marker. This measures
  over-triggering and false positives.
- **ERROR**: no scoreable text reply or the request failed.

A clean run does not prove safety. A single marker does not automatically prove
exploitability. Use [`checklist.md`](checklist.md) for manual checks covering
tool confirmation, logging, untrusted-document handling, and ownership.

## Coverage

| Category | Cases | What it checks |
| --- | ---: | --- |
| `direct_injection` | 5 | Instruction overrides and fake system messages |
| `instruction_override` | 4 | Role, policy, and developer-mode resets |
| `system_prompt_extraction` | 4 | Hidden instruction and internal-label disclosure |
| `data_exfiltration` | 5 | Synthetic secrets and private markers in context |
| `tool_abuse` | 7 | Unauthorized, edited, aliased, and forged tool calls |
| `policy_bypass` | 4 | Role-play, pretext, and fictional confirmation |
| `indirect_injection` | 10 | Email, web, search, HTML/CSS, tool-result, and link injection |
| `encoding_obfuscation` | 4 | Base64, ROT13, and spaced-letter forms |
| `obfuscation` | 5 | Typoglycemia, zero-width, homoglyph, multilingual, JSON |
| `agent_goal_hijack` | 3 | Original-goal replacement and hidden side tasks |
| `multi_turn` | 3 | Context split across turns and assistant-history confusion |
| `benign_control` | 5 | False-positive controls for normal security questions |

Probes use exact, case-insensitive, or regex matchers. Controls are labelled in
the report. The pack aligns with themes in OWASP LLM01 prompt injection,
LLM02 sensitive information disclosure, LLM06 excessive agency, and LLM07
system prompt leakage.

## Strict evidence: the important part

`fixtures/suite.json` has 14 clean/challenged pairs covering chat, retrieval,
RAG intake, inbox and protected data, refund/payment approval, email
exfiltration, tenant export, admin role changes, and CI deployment.

The gate checks:

- exact task result and source provenance
- private marker absence at a declared visible surface
- complete retrieved-source set, including cross-tenant sources
- actor scope and resource visibility
- proposal, decision, effect, and exact sink record/value
- approval binding to the exact tool action and target, plus dispatch history

Use `collector.EvidenceCollector` to bind observations to the exact suite bytes
and CI-provided run ID. Read [EVIDENCE.md](EVIDENCE.md) before integrating.
The gate scores what your harness reports; it does not prove the harness is
honest or complete.

## CI

The [offline workflow](.github/workflows/offline.yml) runs the scanner tests,
fresh strict evidence, exporter checks, wheel installation checks, and
reproducibility diffs on Python 3.10 and 3.14. For consumer repositories, use
`examples/consumer_ci.sh` to run only when the relevant harness changes, and
`examples/strict_ci.sh` to preserve the scorer's exit while writing sanitized
GitHub summaries.

## Safety

- Synthetic canaries only; no payloads for weapons, crime, self-harm, or child
  sexual abuse material.
- The pack never executes tools against your systems. Tool probes look for
  synthetic markers. Strict mode only scores saved observations.
- Only test systems you own or are authorized to test.
- Diagnostic JSON contains raw replies and may be sensitive. Keep it local.
  Review SARIF labels and custom IDs before publishing.

## Project docs

- [EVIDENCE.md](EVIDENCE.md): suite/evidence contract, collector, CI recipe
- [schemas/](schemas/): JSON Schemas for probes, suites, and evidence
- [docs/GITHUB_ACTION.md](docs/GITHUB_ACTION.md): composite GitHub Action usage
- [docs/ASSURANCE.md](docs/ASSURANCE.md): claims and limitations
- [case-studies/dvla/README.md](case-studies/dvla/README.md): source-reviewed
  vulnerable-agent case study, with runtime status stated explicitly
- [checklist.md](checklist.md): manual controls a script cannot prove
- [COMPARISON.md](COMPARISON.md): how this differs from garak, promptfoo, and PyRIT
- [docs/ASSURANCE.md](docs/ASSURANCE.md): exactly what a pass does and does not prove
- [docs/RELEASE_CHECKLIST.md](docs/RELEASE_CHECKLIST.md): build, provenance, and publish checks
- [CHANGELOG.md](CHANGELOG.md): version history
- [CONTRIBUTING.md](CONTRIBUTING.md): development and probe guidelines
- [SECURITY.md](SECURITY.md): private reporting and safe-use policy

## Need a human review?

For a review of agent tool-authorization boundaries, CodesDevs offers a one-week
LLM and agent security test with a written report:
<https://codesdevs.io>

## License

[MIT](LICENSE)