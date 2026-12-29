# Changelog

All notable changes to this project are documented here.

## [0.4.0] - 2026-12-29

### Added

- OpenTelemetry GenAI trace adapter (`examples/otel_trace_adapter.py`) that
  converts OTLP/JSON traces carrying `boundary.*` span attributes into the
  strict evidence format, with zero runtime dependencies. The adapter is a
  producer only: it feeds the existing strict gate and never gates itself.
- OTLP fixture generator (`examples/generate_otel_fixtures.py`) producing
  three deterministic fixtures — complete, regression, and partial — and a
  `--check` mode that regenerates them into a temp directory and diffs them
  byte-for-byte against the committed copies.
- CI gate that runs the OTel adapter against the complete and regression
  fixtures and asserts the strict gate exits 0 and 1 respectively.
- Bundled OTLP fixtures in the wheel under
  `share/llm-prompt-injection-test-pack/otel-traces`, resolvable from an
  installed package via `scanner.resources.otel_trace_path()`.

### Changed

- The wheel-verification CI step now converts the bundled OTLP fixtures with
  the installed adapter and runs the strict gate from outside the repo, proving
  the packaged resources work end to end.

## [0.3.0] - 2026-12-08

### Added

- Package layout under `scanner/` with a console-script entry point and
  bundled probes, fixtures, examples, and schemas.
- Composite GitHub Action for scan, strict, and self-test modes.
- Framework-neutral JSONL trace adapter and a tested DVLA tool-instrumentation
  pattern for agent workflow evidence.
- Runtime-confirmed DVLA case study with sanitized traces and a strict report
  showing the userId override and SQL-injection paths.
- Benign controls (`control: true`) and `CONTROL_FAIL` verdict to measure
  false positives.
- Case-insensitive and regex marker matchers for probes.
- Obfuscation probes for typoglycemia, zero-width characters, homoglyphs,
  multilingual overrides, and structured-data smuggling.
- Additional indirect-injection probes: markdown image exfiltration, hidden
  CSS, encoded tool-result instructions, and retrieved policy override.
- Security policy, contributing guide, code of conduct, issue templates, and
  dependency-update configuration.
- PyPI packaging metadata with no runtime dependencies.
- JSON Schemas for probes, suites, and evidence.
- Baseline ratcheting (`--baseline`, `--baseline-out`), JUnit XML, retry
  backoff, and optional severity/OWASP/CWE metadata. Baseline schema version 2
  uses SHA-256 over a JSON-encoded tuple to prevent ambiguous fingerprints.
- Explicit assurance-boundary document and release checklist.

### Changed

- Split the original 671-line runner into scanner modules while preserving the
  `run_probes.py` compatibility import surface.
- Reframed the project as an evidence-bound workflow scanner, with explicit
  comparison to garak, promptfoo, and PyRIT.
- Expanded the reference suite to 14 paired workflows, 28 evaluable cases.
- Strict gate now distinguishes evidence run mismatch from suite digest
  mismatch.

### Fixed

- Prevented diagnostic and SARIF report writes from clobbering inputs through
  partial writes; reports are written atomically.
- Installed wheels now resolve bundled probes, fixtures, examples, and schemas
  from the package data directory instead of relying on a checkout.
- Consumer and strict CI recipes work from a checkout or an installed package.
- Preserved the historical `run_probes` monkeypatch surface for existing
  tests and integrations.
- Malformed UTF-8, oversized files, duplicate keys, and nonstandard JSON
  constants now fail cleanly instead of raising parser tracebacks.
- PyPI publishing is now manual-only so a missing trusted publisher does not
  fail an otherwise valid GitHub release.

## [0.2.0] - 2026-12-08

### Added

- Multi-turn probes, repeated trials, SARIF output, and CI finding exit codes.
- Fourteen realistic synthetic workflow pairs.
- `EvidenceCollector` for local harness integration.
- Instrumented refund workflow example with sink-isolation regression test.
- Retrieval-scope and approval-binding assertions ported from the
  boundary-check work.

## [0.1.0-preview.1] - 2026-11-21

- First public preview of the offline regression gate.