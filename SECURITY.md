# Security

## Reporting a problem

Report a security problem privately, through GitHub: open the repository's **Security** tab
and choose **Report a vulnerability**
(<https://github.com/THAKKAR82/qivot/security/advisories/new>). Only the maintainers see the
report. Please do not open a public issue for a security problem.

Include what you ran, what happened, and the Qivot version (`pip show qivot`). We will answer
in the advisory.

## Never post tokens or private data

Never put an IBM Quantum API token, an account name, a saved-account file, a Qivot store
(`qci.db`) or calibration data from your own account in a report, an issue or a pull request,
publicly or privately. Qivot never needs your token to investigate a problem. If you posted a
token by mistake, revoke it in your IBM Quantum account first, then tell us.

## What Qivot does with credentials

Qivot uses the network only in `qivot snapshot capture` and `qivot snapshot backfill`, through
the account `qiskit-ibm-runtime` has saved. It does not store tokens. Captured payloads are
redacted before they are stored (`src/qivot/adapters/qiskit_ibm/redact.py`), and a redaction
rule that misses a credential is a security problem worth reporting.

## Supported versions

Fixes go into the latest release on PyPI.
