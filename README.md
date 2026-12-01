# SOLVEX

**Understand the question. Choose the right method. Solve. Verify. Explain.**

SOLVEX is an offline-first educational desktop application. It combines deterministic
solving engines, independent verification, and clear explanations instead of wrapping a
language model around a text box.

This repository contains the **1.0.0** release. It solves typed
mathematics, statistics, chemistry, physics, and computer-science questions, verifies
answers independently where a verifier exists, stores history locally, and can read
printed image or PDF worksheets through a bundled OCR review step. The core works without
an internet connection or a language model.

> SOLVEX is not an AI model. It is an application built around specialized engines.

## What works in 1.0.0

| Area | Status |
|---|---|
| PySide6 desktop application | Working |
| Typed arithmetic and exact fractions | Working |
| Algebraic simplification | Working |
| Linear and quadratic equations | Working |
| Cubic and quartic polynomials (real roots) | Working |
| Linear systems (up to four unknowns) | Working |
| Symbolic differentiation, integration, and two-sided limits | Working |
| Descriptive statistics and simple probability | Working |
| Molar mass, equation balancing, gram/mole conversion | Working |
| Constrained kinematics and mechanics quantities | Working |
| Number-base conversion and algorithm complexity | Working |
| Independent verification and status display | Working |
| Learn, Quick, Check, and Exam Prep modes | Working |
| Local SQLite history with deletion and clear-all | Working |
| Saved-solution Library | Working |
| PNG, JPEG, WebP, BMP, and TIFF input | Working, with a mandatory text-review step |
| PDF input (native text and scanned pages) | Working, up to 20 pages |
| Offline English/Turkish printed-text OCR | Working through RapidOCR and ONNX Runtime |
| Local preferences and diagnostics | Working |
| Optional OpenAI-compatible AI explanation | Working, disabled by default |
| Curated biology, history, geography, literature references | Working for a finite topic list, not verified |
| Windows portable package | Working, unsigned |

Supported typed examples:

```text
2/3 + 5/6
2(x + 3) - 4
3x - 7 = 11
x^2 - 5x + 6 = 0
x^3 - 6x^2 + 11x - 6 = 0
2x + y = 5; x - y = 1
integral of x^2 dx
integral from 0 to 2 of x^2 dx
limit of (sin(x))/x as x -> 0
mean of 2, 4, 6
balance H2 + O2 -> H2O
molar mass of Ca(OH)2
find speed given distance = 100 m, time = 5 s
convert 255 to binary
time complexity of binary search
What is photosynthesis?
Who wrote Hamlet?
What is the capital of France?
```

The physics engine uses a constrained `find <quantity> given <name> = <value> <unit>`
syntax. Free-form word-problem interpretation is deliberately not advertised yet.

## How it works

```text
Text or document
     |
     v
DocumentService (bounded local OCR/PDF extraction) -> review dialog
     |
     v
Question parser  ->  typed ParsedQuestion
     |
     v
Orchestrator  ->  EngineRegistry  ->  Mathematics engine
     |                                   |
     |                                   v
     |                            structured SolutionResult
     |                                   |
     v                                   v
Explanation builder  <-  Verification service (independent checks)
     |
     v
PySide6 solution display  ->  local SQLite history
```

- The **document service** validates file type, size, page count, and image dimensions.
  It prefers embedded PDF text and renders only pages that need recognition. Every
  extraction is shown in an editable review dialog before it reaches the solver.
- The **question parser** normalizes instructional text and identifies the problem type.
- The **orchestrator** selects a registered engine by subject and problem type and owns
  the processing lifecycle.
- Subject engines use restricted parsers. The **mathematics engine** tokenizes user text
  into an internal syntax tree; it is never passed to Python `eval`, `exec`, or SymPy's
  `parse_expr`. Chemistry formulas, statistics data sets, physics givens, and CS base
  conversions are parsed with dedicated bounded grammars.
- The **verification service** checks results without repeating the solving code path:
  equation solutions are substituted back, derivatives are compared with finite
  differences, and simplified expressions are evaluated numerically at sample points.
- The **explanation builder** turns the actual solution and verification records into
  Learn or Quick output. It does not invent calculations.
- **Check mode** compares only the final answer with the solved result; **Exam Prep**
  generates practice questions in the solver's supported syntax and checks each answer.
- The **history repository** stores completed outcomes in SQLite. Questions, answers, and
  library selections stay on the computer. Individual entries can be deleted and the full
  history can be cleared.

## Verification statuses

| Status | Meaning |
|---|---|
| Verified | Independent checks passed |
| Partially verified | Some checks passed; others were skipped or inconclusive |
| Not independently verified | No verification has run |
| Verification failed | A check detected a problem |
| Unsupported | The available verifier cannot evaluate the result |

A solved equation is not automatically labelled verified. The interface shows the
verification status and every check that was run.

## Install and run

### Windows portable release

Download `SOLVEX-1.0.0-windows-x64.zip` and its `.sha256` file from the GitHub Releases
page, verify the checksum, extract the folder, and run `SOLVEX\SOLVEX.exe`. The package is
self-contained: Python, Qt, SymPy, PyMuPDF, RapidOCR, and the OCR models are included. It
is not code-signed, so Windows SmartScreen may show a warning for a newly downloaded
unsigned executable.

```powershell
Get-FileHash .\SOLVEX-1.0.0-windows-x64.zip -Algorithm SHA256
Expand-Archive .\SOLVEX-1.0.0-windows-x64.zip -DestinationPath .
.\SOLVEX\SOLVEX.exe
```

### From source

Requirements: Windows 11, Python 3.14.x, and a local virtual environment. OCR support is
an optional dependency group in source installs; the Windows package includes it.

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev,ocr]"
python -m solvex
```

The first OCR request loads the bundled RapidOCR models and can take a few seconds. No
model is downloaded at runtime.

For development checks:

```powershell
python -m pytest
python -m ruff check .
python -m ruff format --check .
```

The application stores preferences through Qt's local settings store, history in
`%LOCALAPPDATA%\SOLVEX\solvex.sqlite3`, and logs under `%LOCALAPPDATA%\SOLVEX\logs`.
No question content is sent anywhere unless the opt-in AI explanation is configured and
its button is pressed.

## Document input limits

- Images: PNG, JPEG, WebP, BMP, TIFF; maximum 25 MB and 40 megapixels.
- PDFs: maximum 25 MB and 20 pages.
- OCR is designed for printed text. Handwriting is not supported reliably and must be
  corrected in the review dialog.
- Recognition can confuse superscripts, decimal points, and similar symbols. The review
  dialog is mandatory because OCR text is evidence, not an answer.
- Only the first frame of a multi-frame image is read.
- Password-protected and malformed PDFs are rejected.

## Architecture and repository layout

SOLVEX is a modular monolith with a `src` layout:

```text
src/solvex/
  app/            application startup and dependency wiring
  core/           models, question parsing, orchestrator, engine registry
  database/       SQLite migrations and repositories
  documents/      bounded PDF extraction and offline OCR
  engines/        solver engines and the base engine contract
  verification/   independent checks and verification records
  explanation/    Learn and Quick output building
  services/       application-facing question service
  ui/             PySide6 window, views, dialogs, workers, theme
```

Detailed design notes live in [docs/architecture/overview.md](docs/architecture/overview.md).
The decision to build a restricted parser is recorded in
[docs/decisions/0001-restricted-mathematics-parser.md](docs/decisions/0001-restricted-mathematics-parser.md).

## Security and privacy

- User expressions are parsed with a deliberately small grammar. There is no unrestricted
  `eval` or `exec`.
- Input length, expression depth, node count, literal size, and constant exponents are
  bounded.
- Document files are validated and bounded before parsing. PDF and image processing is
  local and offline.
- The application is offline by default, has no telemetry, and makes no network request
  unless the opt-in AI explanation button is pressed.
- History can be deleted entry by entry or cleared completely from the interface.
- AI requests go only to the configured OpenAI-compatible endpoint. The API key is read
  from the process environment and is never stored in settings or history. Remote
  endpoints must use HTTPS. User code execution and plugin loading are not present.

### Optional AI explanation

AI is off unless explicitly enabled. Configure it in the environment before launching:

```powershell
$env:SOLVEX_AI_ENABLED="1"
$env:SOLVEX_AI_BASE_URL="https://your-endpoint.example/v1"
$env:SOLVEX_AI_MODEL="your-model"
$env:SOLVEX_AI_API_KEY="your-key"   # omit for a local server
python -m solvex
```

A local OpenAI-compatible server can use `http://127.0.0.1:8080/v1`; plain HTTP is allowed
only for loopback addresses. The **Explain with AI** button sends the question and
verified solution; the deterministic solver answer remains authoritative.

See [SECURITY.md](SECURITY.md) for reporting and current limitations.

## Testing

The test suite covers the mathematical parser, engine classification and solving,
verification failure detection, the orchestrator workflow, parser safety, SQLite history
and deletion, native PDF extraction, scanned-page OCR, and image recognition. OCR tests
are skipped when the optional OCR group is not installed. Run:

```powershell
python -m pytest
```

Tests are deterministic and do not require a display. The release build additionally runs
offscreen GUI and OCR self-tests against the packaged executable.

## Roadmap

The next milestones, in order:

1. Expand mathematics with matrix tools and complex-number arithmetic.
2. Expand the reviewed humanities reference packs and add more source exercises.

Features are advertised only after they have an implementation and tests.

## Known limitations

- Typed input only; document input supplies text to the same parsers.
- Polynomial equations are solved over the reals and only up to degree four; complex
  roots are not reported.
- Linear systems are limited to four equations and four unknowns. Nonlinear systems and
  parameterized solution families are not displayed.
- Integration is limited to one variable and finite definite bounds. Limits at infinity
  and matrix operations are not implemented yet.
- Function support is limited to `sin`, `cos`, `tan`, `asin`, `acos`, `atan`, `sqrt`,
  `exp`, `log`, `ln`, and `abs`.
- Physics uses a constrained given/target syntax, not free-form word-problem parsing.
- Biology, history, geography, and literature use a small curated reference pack. They
  answer only listed introductory topics, and those answers are not computed or
  independently verified; the cited source is shown.
- Turkish and English interface strings are not localized yet.
- OCR is printed-text recognition, not handwriting recognition. The review step is
  mandatory.
- Verification is independent of the solving path but still has limits; the interface
  reports when a check cannot run.
- AI explanation is optional and disabled by default. It is not used for solving or
  verification, and its text is labelled as not verified. A model server or API endpoint
  is required.
- The Windows package is a portable one-directory ZIP; it is not code-signed and has no
automatic updater.

## License

SOLVEX is distributed under the GNU Affero General Public License, version 3. See
[LICENSE](LICENSE) and [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). PyMuPDF is
AGPL-licensed, so the distributed application as a whole uses AGPL-3.0.

The distributed package includes AGPL-compatible dependencies and third-party notices.
See THIRD_PARTY_NOTICES.md for the dependency license summary.
