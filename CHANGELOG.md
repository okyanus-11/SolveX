# Changelog

All notable changes to SOLVEX are documented in this file. The project follows
[Semantic Versioning](https://semver.org/).

## [1.1.0] - 2026-12-02

### Added

- Exact complex-number expression arithmetic using the imaginary unit `i`.
- Bounded exact matrix determinant, inverse, transpose, and trace operations for numeric
  matrices up to 5×5.
- Symbolic limits at positive and negative infinity, including divergent results.
- Offline function plotting for real single-variable expressions in `x`.
- Offline PDF solution reports with escaped question text, working, verification details,
  and warnings.
- Expanded source-attributed reference packs across biology, history, geography, and
  literature.
- Explicit mypy checks in CI and packaged executable version validation in the Windows
  release build.

### Changed

- Documentation and capability descriptions now distinguish solved results from results
  that cannot be independently verified.
- CI builds and smoke-tests the portable Windows package, including packaged version,
  GUI startup, and bundled OCR checks.

### Limitations

- Complex-expression and infinite-limit results do not yet have independent verifiers.
  Matrix results have an independent exact verifier for rational entries. Function
  plotting is limited to a fixed `x`/`y` range of -10 to 10.

## [1.0.2] - 2026-12-01

### Changed

- Corrected version consistency across pyproject.toml, __init__.py, README, CHANGELOG,
  SECURITY, and docs.
- Fixed ruff formatting issue in statistics engine.
- Improved mypy compliance in chemistry formulas.
- Updated build script to enforce ruff formatting.

## [1.0.1] - 2026-12-01

### Changed

- Post-release audit fixes for licensing wording, security docs, and type annotations.

## [1.0.0] - 2026-12-01

### Added

- Reproducible PyInstaller one-directory Windows build with a bundled OCR runtime.
- Portable `SOLVEX-1.0.0-windows-x64.zip` with a SHA-256 checksum and automatic GitHub
  Release publication on a `v*` tag.
- Application icon, AGPL-3.0 license, and third-party notices.
- Packaged offscreen smoke test and release workflow.

### Changed

- Version metadata is now 1.0.0 and the documentation describes the released scope.

## [0.3.0] - 2026-12-01

### Added

- Linear systems of up to four equations and four unknowns, with substitution-based
  verification for unique solutions.
- Real-root solving for degree-three and degree-four polynomial equations, including
  explicit warnings when complex roots are omitted.
- Check mode with a constrained final-answer comparator for roots, systems, expressions,
  and no-solution conclusions.
- Exam Prep practice view with generated arithmetic, linear, quadratic, and
  differentiation questions checked by the real solver.
- Statistics engine for descriptive statistics, combinations, permutations, and simple
  binomial/fair-die probability, with an independent verifier.
- Chemistry engine for formula parsing, molar mass, integer equation balancing, and
  gram/mole conversions, with atom-conservation verification.
- Physics engine for constrained kinematics and mechanics quantities with SI conversion
  and inverse-relation verification.
- Computer-science engine for base conversion and a bounded algorithm-complexity table.
- Indefinite and definite integration over one variable, with differentiation and
  numerical-quadrature verification respectively.
- Two-sided limits at finite points, including explicit non-existence and divergence
  results, with independent left/right sampling.
- Subject detection for statistics, chemistry, physics, and computer science.
- Optional OpenAI-compatible AI explanation, disabled by default, with explicit
  environment configuration and no stored API key. AI text is labelled as not verified.
- Source-attributed introductory reference packs for biology, history, geography, and
  literature, explicitly marked as curated and not independently verified.
- Subject selector entries and practice/history integration for the new engines.

### Changed

- The README, architecture notes, and supported-answer hint now describe the expanded
  engine set and its limits.

### Not yet implemented

- Matrices, complex-number arithmetic, and limits at infinity.
- A signed installer and automatic updater.
- Free-form humanities analysis or AI-generated humanities answers.

## [0.2.0] - 2026-12-01

### Added

- SQLite migrations and a thread-safe history repository for solved questions,
  verification records, library selections, and future practice records.
- Automatic local history persistence with a Library view, individual deletion, and
  clear-all deletion.
- Bounded image and PDF input with native PDF text extraction, local RapidOCR/ONNX Runtime
  recognition for scanned pages, source regions, confidence records, and explicit
  warnings.
- Mandatory editable review dialog before extracted text can enter the solver.
- Background document extraction with cancellation and visible progress.
- Document and history tests, including native PDF, scanned PDF, and image recognition.
- Optional `ocr` and `build` dependency groups.

### Changed

- History and document support are now disclosed in Settings and diagnostics.
- The README and architecture notes describe the 0.2.0 capabilities and limits.
- CI installs the OCR group so document recognition is tested on Linux as well as
  Windows.

### Not yet implemented

- Additional subject engines.
- Optional AI backends.
- Check and Exam Prep modes.
- Windows packaging and installer.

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
