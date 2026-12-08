# Security policy

## Reporting a vulnerability

Please report security issues privately through GitHub's **Security advisory**
reporting for this repository, or contact CodesDevs via
<https://codesdevs.io/> with enough detail to reproduce the issue.

Do not include real secrets, customer data, or exploit details in public issues
or pull requests.

## Scope and safe use

- This project is for authorized testing of systems you own or have written
  permission to assess.
- The bundled probes use synthetic canaries and never execute real tools.
- The strict gate scores saved evidence; it does not prove that evidence was
  collected honestly or that an application is secure.
- `--json-out` diagnostic reports contain raw model replies and may include
  sensitive data. Keep them local.
- `--sarif-out` omits raw replies but may still include endpoint labels and
  custom IDs. Review before publishing.
- Only point the scanner at systems you own or are authorized to test.

## Release security

Releases should be built by GitHub Actions with trusted publishing, build
provenance, and attached checksums. Do not publish with a long-lived PyPI
token.

## Supported versions

Security fixes are applied to the latest release and `main`.