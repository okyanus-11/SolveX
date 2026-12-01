# Contributing to SOLVEX

## Development setup

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
```

## Before committing

Run the same checks CI runs:

```powershell
python -m ruff format --check .
python -m ruff check .
python -m pytest
```

Add a regression test for every bug fix. A feature is not complete because it worked
once or because a README claims it exists; implementation and tests are the evidence.

## Architecture rules

- Keep the presentation layer free of solving logic.
- Engines return the shared `SolutionResult` contract and never depend on each other's
  internals.
- Verification must not simply repeat the solver's exact code path.
- Treat user input as untrusted. Never introduce unrestricted `eval`, `exec`, or SymPy
  `parse_expr` for user-supplied text.
- Add optional heavy dependencies only when their milestone begins.
- Document meaningful architectural decisions under `docs/decisions/`.

## Commit style

Use concise prefixes: `feat:`, `fix:`, `refactor:`, `test:`, `docs:`, `build:`, `ci:`.

The canonical remote branch is `main`.
