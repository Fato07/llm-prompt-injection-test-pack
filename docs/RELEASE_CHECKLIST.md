# Release checklist

Use this checklist for a public release. Publishing is an outward-facing action
and requires maintainer approval.

## 1. Prepare the candidate

- [ ] `main` is green on the supported Python matrix.
- [ ] `CHANGELOG.md` has the version and date.
- [ ] `pyproject.toml` version matches the changelog.
- [ ] README counts, links, and install instructions match the code.
- [ ] `docs/ASSURANCE.md` still matches the scoring behavior.
- [ ] The pilot kit remains pinned to its intended historical tag, or is
      deliberately updated with new expected counts.

## 2. Verify locally

```bash
python3 -m unittest discover -s tests -v
python3 run_probes.py --self-test
python3 run_probes.py --strict --suite fixtures/suite.json \
  --evidence fixtures/observations.json --expect-run reference-v2 \
  --json-out /tmp/strict.json
python3 -m examples.reference_evidence > /tmp/observations.json
cmp fixtures/observations.json /tmp/observations.json
python3 -m examples.offline_proof > /tmp/proof.json
cmp examples/proof-results.json /tmp/proof.json
python3 -m examples.instrumented_workflow
python3 -m examples.retrieval_evidence --run-id release-check > /tmp/retrieval.json
python3 run_probes.py --strict --suite examples/retrieval-suite.json \
  --evidence /tmp/retrieval.json --expect-run release-check
python3 -m examples.approval_evidence --run-id release-check > /tmp/approval.json
python3 run_probes.py --strict --suite examples/approval-suite.json \
  --evidence /tmp/approval.json --expect-run release-check
python3 -m pip install --disable-pip-version-check build==1.6.1
python3 -m build
python3 -m pip install --force-reinstall dist/*.whl
cd /tmp && llm-prompt-injection-test-pack --version && llm-prompt-injection-test-pack --self-test
```

- [ ] Reference observations and proof reproduce byte-for-byte.
- [ ] Strict reference report is 28/28 evaluable and exit `0`.
- [ ] The wheel contains the console script and bundled probes.
- [ ] No raw replies, secrets, or private fixture values are in committed files.

## 3. Optional: configure trusted publishing

PyPI distribution is optional. The GitHub release assets are canonical. If
PyPI distribution is desired, do not use a long-lived PyPI token:

1. In PyPI, create a pending trusted publisher for this repository.
2. Use workflow `release.yml` and environment `pypi`.
3. In GitHub, create the `pypi` environment and add required reviewers.
4. Repeat for TestPyPI with environment `testpypi` if desired.
5. Enable private vulnerability reporting, Dependabot security updates, secret
   scanning, and push protection.

The release workflow uses OIDC (`id-token: write`) and builds provenance. It
publishes to PyPI only when manually dispatched with target `pypi`; normal
release events run only the build and provenance jobs.

## 4. Publish

- [ ] Create a signed tag and GitHub release for the candidate.
- [ ] Attach `dist/*`, `SHA256SUMS`, `examples/strict-gate.json`, and
      `examples/proof-results.json`.
- [ ] Publish the GitHub release.
- [ ] Confirm the release workflow's build and provenance jobs pass.
- [ ] If PyPI distribution is desired, run the workflow manually with target
      `pypi` after configuring the trusted publisher, then confirm the package
      on PyPI.

## 5. Verify the published artifacts

```bash
python3 -m pip install --no-cache-dir --force-reinstall dist/*.whl
llm-prompt-injection-test-pack --self-test
gh attestation verify dist/*.whl --repo Fato07/llm-prompt-injection-test-pack
```

If PyPI publishing was enabled, also verify the index install:

```bash
python3 -m pip install --no-cache-dir --upgrade llm-prompt-injection-test-pack
llm-prompt-injection-test-pack --self-test
```

- [ ] Package installs with no runtime dependencies.
- [ ] The console script runs the bundled 59 probes.
- [ ] Provenance verification succeeds.
- [ ] Release notes state the assurance limits from `docs/ASSURANCE.md`.

## Rollback

If the release is broken, do not delete evidence. Yank the PyPI release with a
clear reason, publish a fixed patch version, and update the changelog. Never
reuse a version number.