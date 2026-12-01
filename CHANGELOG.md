# Changelog

All notable changes to SOLVEX are documented in this file. The project follows
[Semantic Versioning](https://semver.org/).

## [0.1.0] - 2026-12-01

### Added

- Python 3.14 `src` package, project metadata, virtual-environment workflow, and CI
  configuration.
- Typed question and solution contracts, engine registry, orchestrator, and application
  service.
- PySide6 desktop application with Home, Solve, and Settings views.
- Restricted mathematical tokenizer and parser with no Python `eval` or SymPy
  `parse_expr`.
- Mathematics engine for exact arithmetic, algebraic simplification, linear equations,
  quadratic equations with real roots, and symbolic differentiation.
- Independent verification for equations, expressions, and derivatives, with explicit
  verification statuses.
- Learn and Quick explanation modes built from the actual engine and verifier records.
- Background solving worker with cooperative cancellation and responsive result
  rendering.
- Unit, integration, and parser security tests.

### Not yet implemented

- OCR and PDF input.
- Additional subject engines.
- SQLite history and saved solutions.
- Optional AI backends.
- Check and Exam Prep modes.
- Windows packaging and installer.
