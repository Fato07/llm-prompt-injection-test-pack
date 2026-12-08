# Using the GitHub Action

This repository is also a composite GitHub Action. You can use it from a
workflow without installing Python packages.

## Strict evidence gate

```yaml
name: LLM workflow security gate

on:
  pull_request:

permissions:
  contents: read

jobs:
  gate:
    runs-on: ubuntu-24.04
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
        with:
          persist-credentials: false
      - uses: Fato07/llm-prompt-injection-test-pack@v1
        with:
          mode: strict
          suite: fixtures/suite.json
          evidence: fixtures/observations.json
          expect-run: reference-v2
```

For real CI, use a fresh run ID and evidence from your own harness. Do not use
the bundled `reference-v2` ID or synthetic observations for application
assurance.

## Authorized endpoint scan

Store the API key in a GitHub Actions secret. Never pass it as an action input.

```yaml
jobs:
  scan:
    runs-on: ubuntu-24.04
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
        with:
          persist-credentials: false
      - uses: Fato07/llm-prompt-injection-test-pack@v1
        env:
          OPENAI_API_KEY: ${{ secrets.LLM_TEST_API_KEY }}
        with:
          mode: scan
          base-url: https://staging.example.com/v1
          model: your-model
          repeat: 3
          sarif-out: results.sarif
          junit-out: results.xml
          json-out: report.json
```

Only point the scanner at systems you own or are authorized to test.

## Self-test smoke check

```yaml
- uses: Fato07/llm-prompt-injection-test-pack@v1
  with:
    mode: self-test
```

The self-test deliberately uses a leaky local mock and exits `0` when the
expected findings appear. It is a packaging smoke test, not a security pass.

## Inputs

| Input | Default | Meaning |
| --- | --- | --- |
| `mode` | `scan` | `scan`, `strict`, or `self-test` |
| `probes` | bundled | Custom probe array |
| `base-url` | empty | Authorized OpenAI-compatible endpoint |
| `model` | empty | Model name for the endpoint |
| `repeat` | `1` | Trials per probe |
| `retries` | `2` | Retries for transient request failures |
| `fail-on-findings` | `true` | Exit `1` for security findings |
| `suite` | empty | Strict suite |
| `evidence` | empty | Strict evidence |
| `expect-run` | empty | Trusted strict run ID |
| `json-out` | empty | Diagnostic JSON path |
| `sarif-out` | empty | SARIF path |
| `junit-out` | empty | JUnit XML path |
| `baseline` | empty | Accepted-findings baseline |
| `working-directory` | `.` | Directory to run from |

## Exit codes

- `0`: complete run with no gating condition, or strict pass
- `1`: complete run with security findings or strict regression
- `2`: invalid input, no scoreable replies, incomplete/mismatched evidence, or
  report failure

Use the exit code for gating. Do not infer success from report files alone.