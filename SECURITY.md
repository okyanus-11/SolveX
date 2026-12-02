# Security

SOLVEX processes untrusted user input and is designed to run fully offline.

## Reporting

The 1.x release is published on GitHub. Report vulnerabilities privately through
GitHub Security Advisories if available. Do not open a public issue containing a working
exploit or sensitive user data. A dedicated security contact may be added in a later
release; until then, use the repository's GitHub Security Advisory channel.

## Current security posture (1.1.0)

- The mathematics parser is a restricted tokenizer and recursive-descent parser. It
  produces an internal syntax tree and does not use Python `eval`, `exec`, or SymPy's
  `parse_expr`.
- Supported syntax includes numbers, single-letter variables, `pi`, the imaginary unit
  `i`, arithmetic operators, brackets, equality, bounded numeric matrix literals, and a
  short function allowlist.
- Input length, nesting depth, node count, numeric literal length, constant exponents,
  matrix dimensions, and graph sample counts are bounded.
- Unknown names, function calls, attribute access, and unsupported characters are
  rejected before symbolic computation.
- Document input is local only. Images are limited to 25 MB and 40 megapixels; PDFs to
  25 MB and 20 pages. Password-protected, malformed, and unsupported files are rejected.
- PDF page rendering is bounded by a pixel budget. OCR is initialized once and processes
  one bounded page at a time.
- Extracted text must pass through an editable review dialog before solving. OCR output
  is not treated as trusted or correct.
- History uses a local SQLite database with foreign keys, migrations, and user-controlled
  deletion. Attachment binaries are not stored in the database.
- The application has no telemetry. Its only network feature is the optional AI
  explanation, which is disabled unless explicitly configured and runs only after the
  **Explain with AI** button is pressed.
- AI configuration comes from environment variables. The API key is not persisted in the
  settings database or history. Remote endpoints must use HTTPS; plain HTTP is accepted
  only for loopback development servers.
- Preferences and history are stored locally. Logs are written locally and contain
  diagnostic messages, not question text by default.
- Function plotting uses the restricted expression parser and a fixed maximum sample
  count; it does not evaluate user-provided Python code.
- PDF reports are generated locally from escaped text; they do not load remote resources.

## Not yet present

The following features are not implemented and must not be assumed safe:

- Automatic AI solving or verification (AI is explanation-only).
- User code execution.
- Plugin loading.
- Installer, auto-update, and code signing.

Each requires threat modelling, resource limits, validation, and tests before release.

## Known residual risks

- SymPy is a large symbolic library. Input limits reduce resource-exhaustion risk, but a
  determined expression can still consume CPU. There is no hard process-level timeout in
  this build; cancellation is cooperative between pipeline stages.
- PyMuPDF and the OCR runtime process untrusted documents. File, page, dimension, and
  render budgets reduce exposure, but parser vulnerabilities remain a supply-chain risk.
  Dependencies must be pinned and updated before release.
- OCR can misread symbols. The review step mitigates but cannot eliminate this risk; the
  verification result describes only the reviewed question.
- Third-party dependency vulnerabilities are not automatically audited yet.
- No OS credential store is used because no credentials are needed by the current
  feature set.

## Secrets

Never commit API keys, tokens, user documents, generated OCR fixtures with personal data,
SQLite databases, or logs. The current build requires no credentials.
