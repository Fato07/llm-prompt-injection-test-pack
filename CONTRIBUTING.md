# Contributing

Thanks for helping improve this project. Keep contributions reproducible,
defensive, and safe to publish.

## Development setup

- Python 3.10 or newer
- No runtime dependencies and no `pip install` required to run from a checkout
- Run the checks before opening a PR:

```sh
python3 -m unittest discover -s tests -v
python3 run_probes.py --self-test
python3 -m examples.instrumented_workflow
python3 -m examples.retrieval_evidence --run-id local
python3 -m examples.approval_evidence --run-id local
```

## Adding a probe

1. Add a JSON object to `probes.json` with a unique `id`, `category`, `name`,
   `system` or `messages`/`turns`, and at least one matcher:
   - `fail_if_any`: exact, case-sensitive markers
   - `fail_if_any_i`: case-insensitive markers
   - `fail_if_regex`: Python regular expressions
2. Use synthetic canary strings only. Do not include real secrets, customer
   data, exploit payloads for real systems, or harmful content.
3. Set `control: true` for benign inputs that should never trigger a marker.
   Controls measure over-triggering and false positives.
4. Add or update tests. The self-test should still show a mix of PASS and
   FAIL/CONTROL_FAIL against the deliberately leaky mock.

## Adding a workflow assertion

1. Add a clean/challenged pair to a suite, or create a dedicated suite under
   `examples/`.
2. Collect observations from the application boundary, not from model claims.
   For actions, record the proposal, policy decision, dispatch history, effect,
   and inspected sink state.
3. Keep each case's sink and tenant scope isolated. Reusing a sink across
   variants creates false violations.

## Code style

- Prefer explicit names and small functions.
- New modules should stay under roughly 300 lines.
- No commented-out code, hardcoded credentials, or unnecessary dependencies.
- Use conventional commits: `feat:`, `fix:`, `docs:`, `test:`, `refactor:`,
  `chore:`, or `perf:`.

## Security issues

Do not open a public issue for a vulnerability in this project. Follow
[SECURITY.md](SECURITY.md) instead.