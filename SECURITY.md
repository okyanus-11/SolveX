# Security

SOLVEX processes untrusted user input and is designed to run fully offline.

## Reporting

Once the repository has a published remote, report vulnerabilities through the
repository's private security advisory channel. Do not open a public issue containing a
working exploit or sensitive user data. A dedicated security contact will be added before
the first public release.

## Current security posture (0.1.0)

- The mathematics parser is a restricted tokenizer and recursive-descent parser. It
  produces an internal syntax tree and does not use Python `eval`, `exec`, or SymPy's
  `parse_expr`.
- Supported syntax is limited to numbers, single-letter variables, `pi`, arithmetic
  operators, brackets, equality, and a short function allowlist.
- Input length, nesting depth, node count, numeric literal length, and constant exponents
  are bounded.
- Unknown names, function calls, attribute access, and unsupported characters are
  rejected before symbolic computation.
- The application has no network code, no telemetry, and no document upload.
- Preferences are stored locally. Logs are written locally and contain diagnostic
  messages, not question text by default.

## Not yet present

The following features are not implemented and must not be assumed safe:

- OCR and image/PDF processing.
- Remote AI providers.
- Local model loading.
- User code execution.
- Plugin loading.
- SQLite history and attachment storage.
- Installer and auto-update.

Each requires threat modelling, resource limits, validation, and tests before release.

## Known residual risks

- SymPy is a large symbolic library. Input limits reduce resource-exhaustion risk, but a
  determined expression can still consume CPU. There is no hard process-level timeout in
  this build; cancellation is cooperative between pipeline stages.
- Third-party dependency vulnerabilities are not automatically audited yet.
- No OS credential store is used because no credentials are needed by the current
  feature set.

## Secrets

Never commit API keys, tokens, or user documents. The current build requires no
credentials.
