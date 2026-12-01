# SOLVEX

**Understand the question. Choose the right method. Solve. Verify. Explain.**

SOLVEX is an offline-first educational desktop application. It combines deterministic
solving engines, independent verification, and clear explanations instead of wrapping a
language model around a text box.

This repository contains the first working release, **0.1.0**. The current build solves
typed mathematics questions on Windows using PySide6 and SymPy, verifies the answer
independently where possible, and explains the method in Learn or Quick mode.

> SOLVEX is not an AI model. It is an application built around specialized engines. The
> deterministic core works without an internet connection or a language model.

## What works in 0.1.0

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
| Local preferences and diagnostics | Working |
| OCR, PDF import, AI, history, Exam Prep | Not implemented yet |

Supported examples:

```text
2/3 + 5/6
2(x + 3) - 4
3x - 7 = 11
x^2 - 5x + 6 = 0
derivative of x^3 - 3x
```

## How it works

```text
User question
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
PySide6 solution display
```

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
- Heavy work runs on a Qt worker thread, and the engine honours cooperative
  cancellation.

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

Requirements: Windows 11, Python 3.14.x, and a local virtual environment.

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
python -m solvex
```

For development checks:

```powershell
python -m pytest
python -m ruff check .
python -m ruff format --check .
```

The application stores preferences through Qt's local settings store. Application logs
are written under `%LOCALAPPDATA%\SOLVEX\logs`. No question content is sent anywhere.

## Architecture and repository layout

SOLVEX is a modular monolith with a `src` layout:

```text
src/solvex/
  app/            application startup and dependency wiring
  core/           models, question parsing, orchestrator, engine registry
  engines/        solver engines and the base engine contract
  verification/   independent checks and verification records
  explanation/    Learn and Quick output building
  services/       application-facing question service
  ui/             PySide6 window, views, components, workers, theme
```

Detailed design notes live in [docs/architecture/overview.md](docs/architecture/overview.md).
The decision to build a restricted parser is recorded in
[docs/decisions/0001-restricted-mathematics-parser.md](docs/decisions/0001-restricted-mathematics-parser.md).

## Security and privacy

- User expressions are parsed with a deliberately small grammar. There is no unrestricted
  `eval` or `exec`.
- Input length, expression depth, node count, literal size, and constant exponents are
  bounded.
- The application is offline by default and has no telemetry.
- The current build does not upload documents or questions.
- Remote AI, untrusted code execution, OCR, and PDF handling are not present yet. Each
  requires separate security work before it is enabled.

See [SECURITY.md](SECURITY.md) for reporting and current limitations.

## Testing

The test suite covers the mathematical parser, engine classification and solving,
verification failure detection, the orchestrator workflow, and parser safety. Run:

```powershell
python -m pytest
```

Tests are deterministic and do not require a display. UI startup can be checked with an
offscreen Qt platform by developers; it is not part of the automated suite yet.

## Roadmap

The next milestones, in order:

1. Expand the mathematics engine (systems, polynomials, calculus, matrices).
2. Persist questions and solutions in SQLite with user-controlled deletion.
3. Add validated image and PDF input with an OCR review step.
4. Add physics, chemistry, statistics, and computer-science engines.
5. Add optional local AI for interpretation and explanation only.
6. Complete Learn, Quick, Check, and Exam Prep modes.
7. Package and test a Windows release candidate.

Features are advertised only after they have an implementation and tests.

## Known limitations

- Only typed mathematics questions are accepted.
- Quadratic equations are solved over the reals; complex roots are not reported yet.
- Equations above degree two are not solved yet.
- Only single-variable equations are supported.
- Function support is limited to `sin`, `cos`, `tan`, `asin`, `acos`, `atan`, `sqrt`,
  `exp`, `log`, `ln`, and `abs`.
- Turkish and English interface strings are not localized yet.
- There is no history database, document input, or AI backend in this build.
- Verification is independent of the solving path but still has limits; the interface
  reports when a check cannot run.

## License

A distribution license has not been selected yet. Until the dependency and distribution
review is complete, treat the source as all rights reserved and do not redistribute
builds.
