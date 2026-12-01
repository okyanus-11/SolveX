# SOLVEX

**Understand the question. Choose the right method. Solve. Verify. Explain.**

SOLVEX is an offline-first educational desktop application. It combines deterministic
solving engines, independent verification, and clear explanations instead of wrapping a
language model around a text box.

This repository contains the working **0.2.0** development release. It solves typed
mathematics questions, verifies the answer independently, stores history locally, and can
read printed image or PDF worksheets through a bundled OCR review step. The core works
without an internet connection or a language model.

> SOLVEX is not an AI model. It is an application built around specialized engines.

## What works in 0.2.0

| Area | Status |
|---|---|
| PySide6 desktop application | Working |
| Typed arithmetic and exact fractions | Working |
| Algebraic simplification | Working |
| Linear equations | Working |
| Quadratic equations (real solutions) | Working |
| Symbolic differentiation | Working |
| Independent verification and status display | Working |
| Learn and Quick explanation modes | Working |
| Local SQLite history with deletion and clear-all | Working |
| Saved-solution Library | Working |
| PNG, JPEG, WebP, BMP, and TIFF input | Working, with a mandatory text-review step |
| PDF input (native text and scanned pages) | Working, up to 20 pages |
| Offline English/Turkish printed-text OCR | Working through RapidOCR and ONNX Runtime |
| Local preferences and diagnostics | Working |
| Additional subject engines, AI, Check, Exam Prep | Not implemented yet |

Supported typed examples:

```text
2/3 + 5/6
2(x + 3) - 4
3x - 7 = 11
x^2 - 5x + 6 = 0
derivative of x^3 - 3x
```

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
- The **orchestrator** selects a registered engine and owns the processing lifecycle.
- The **mathematics engine** uses a restricted mathematical grammar and SymPy. User text
  is tokenized and parsed into an internal syntax tree; it is never passed to Python
  `eval`, `exec`, or SymPy's `parse_expr`.
- The **verification service** checks results without repeating the solving code path:
  equation solutions are substituted back, derivatives are compared with finite
  differences, and simplified expressions are evaluated numerically at sample points.
- The **explanation builder** turns the actual solution and verification records into
  Learn or Quick output. It does not invent calculations.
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

Requirements: Windows 11, Python 3.14.x, and a local virtual environment. OCR support is
an optional dependency group in source installs; packaged builds will include it.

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
No question content is sent anywhere.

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
- The application is offline by default and has no telemetry.
- History can be deleted entry by entry or cleared completely from the interface.
- Remote AI, user code execution, and plugin loading are not present. Each requires
  separate security work before it is enabled.

See [SECURITY.md](SECURITY.md) for reporting and current limitations.

## Testing

The test suite covers the mathematical parser, engine classification and solving,
verification failure detection, the orchestrator workflow, parser safety, SQLite history
and deletion, native PDF extraction, scanned-page OCR, and image recognition. OCR tests
are skipped when the optional OCR group is not installed. Run:

```powershell
python -m pytest
```

Tests are deterministic and do not require a display. UI startup can be checked with an
offscreen Qt platform by developers; it is not part of the automated suite yet.

## Roadmap

The next milestones, in order:

1. Expand the mathematics engine (systems, polynomials, calculus, matrices).
2. Add physics, chemistry, statistics, and computer-science engines.
3. Complete Learn, Quick, Check, and Exam Prep modes.
4. Add optional local or remote AI for interpretation and explanation only.
5. Package and test a Windows release candidate.

Features are advertised only after they have an implementation and tests.

## Known limitations

- Only typed mathematics questions are accepted by the solver; document input only
  supplies text to that same parser.
- Quadratic equations are solved over the reals; complex roots are not reported yet.
- Equations above degree two are not solved yet.
- Only single-variable equations are supported.
- Function support is limited to `sin`, `cos`, `tan`, `asin`, `acos`, `atan`, `sqrt`,
  `exp`, `log`, `ln`, and `abs`.
- Turkish and English interface strings are not localized yet.
- OCR is printed-text recognition, not handwriting recognition. The review step is
  mandatory.
- Verification is independent of the solving path but still has limits; the interface
  reports when a check cannot run.
- There is no AI backend in this build.

## License

A distribution license has not been selected yet. Until the dependency and distribution
review is complete, treat the source as all rights reserved and do not redistribute
builds.
