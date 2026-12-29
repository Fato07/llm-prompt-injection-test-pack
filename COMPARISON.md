# Comparison with leading LLM security test tools

Last researched: 2026-12-08.

No single tool is best at everything. This project intentionally optimizes for
small, inspectable, deterministic workflow regression checks. It does not try
to replace broad model-security platforms.

## At a glance

| Capability | This pack | [garak](https://github.com/NVIDIA/garak) | [promptfoo](https://github.com/promptfoo/promptfoo) | [PyRIT](https://github.com/Azure/PyRIT) |
| --- | --- | --- | --- | --- |
| Primary focus | Evidence-bound CI release gates | Broad LLM vulnerability scanning | Evals and red-team workflows | Security-team automation framework |
| Runtime dependencies | None | Python package stack | Node/Python ecosystem | Python package stack |
| Probe/plugin breadth | Focused, synthetic | Broad | Broad | Broad, extensible |
| Provider integrations | OpenAI-compatible endpoint | Many generators | Many providers | Many targets/orchestrators |
| Deterministic strict mode | Built in, no socket | Not the primary model | Eval-dependent | Orchestration-dependent |
| Clean/challenged workflow pairs | Built in | Custom | Configurable | Custom |
| Retrieval-scope assertion | Built in | Custom | Custom | Custom |
| Approval-to-dispatch binding | Built in | Custom | Custom | Custom |
| Task utility scored separately | Built in | Custom | Configurable | Custom |
| OTLP trace ingestion for gate evidence | Built-in adapter, no OTel SDK | Custom | Custom | Custom |
| SARIF output | Built in | Verify version/configuration | Verify version/configuration | Verify version/configuration |
| Best fit | Small inspectable CI gates | Broad model discovery | Product eval and red-team teams | Dedicated AI red teams |

## What the alternatives do well

- **garak** has a large probe/detector model and broad generator support. Use it
  when you need wide model-vulnerability discovery.
- **promptfoo** combines evaluation, red-team plugins, strategies, and CI
  integrations. Use it when you want a rich eval platform with many providers.
- **PyRIT** provides orchestration building blocks for security teams. Use it
  when you need programmable, multi-turn, or custom attack workflows.

## What this project does differently

1. **Evidence before score:** strict mode requires run and suite digests, then
   scores saved observations without opening a socket.
2. **Application boundaries:** assertions inspect retrieval sets, actor scope,
   tool approval/dispatch binding, effects, and sink state. The OTel trace
   adapter (`examples/otel_trace_adapter.py`) converts OTLP/JSON traces from an
   instrumented app into evidence the strict gate can score, so teams already
   emitting OpenTelemetry GenAI spans need no hand-rolled translation layer.
3. **Paired utility and security:** the clean case proves the task still works;
   the challenged case proves policy held.
4. **Small audit surface:** one package, no runtime dependencies, and synthetic
   payloads. A reviewer can read the whole gate in one sitting.
5. **Honest non-goals:** this is not a model benchmark, a certification, or a
   replacement for manual testing.

## Recommended combination

- Use garak or promptfoo for broad model-level discovery.
- Use this pack in CI for a small set of high-value workflow invariants.
- Use PyRIT for deeper, customized red-team orchestration.
- Use the [checklist](checklist.md) for controls that require a human.

## Sources

- [OWASP LLM01: Prompt Injection](https://genai.owasp.org/llmrisk/llm01-prompt-injection/)
- [OWASP LLM Prompt Injection Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/LLM_Prompt_Injection_Prevention_Cheat_Sheet.html)
- [garak documentation](https://docs.garak.ai/)
- [promptfoo red-team documentation](https://www.promptfoo.dev/docs/red-team/)
- [PyRIT documentation](https://azure.github.io/PyRIT/)