# SOLVEX architecture overview

Status: implementation 1.1.0

SOLVEX is a modular monolith. The desktop process contains clearly separated layers, and
each solving engine is independently testable. The default workflow is local; the
optional AI explanation feature can contact only the explicitly configured endpoint.

## Layers

```text
PySide6 views
    |-- DocumentService -> ExtractedDocument -> review dialog
    |
QuestionService -> QuestionParser -> ParsedQuestion
    |
Orchestrator
    |-- EngineRegistry -> Mathematics, Statistics, Chemistry, Physics, CS, reference engines
    |-- VerificationService -> subject verifier
    |-- ExplanationBuilder -> Explanation
    |
SolveOutcome (question + solution + explanation)
    |
HistoryRepository -> SQLite (history and Library)
```

### Presentation

`solvex.ui` owns windows, navigation, input, progress, cancellation, and result
rendering, offline function plots, and PDF report export. It contains no solving logic.
Solvers and document extraction run through `QRunnable` workers so the event loop is never blocked.

### Application service

`QuestionService` validates that a question exists, asks the parser to create a typed
`ParsedQuestion`, and sends it to the orchestrator. The UI depends on this service, not on
individual engines.

### Document input

`DocumentService` accepts only bounded local files. It validates size, suffix, image
dimensions, PDF page count, encryption, and parse success before recognition. Embedded
PDF text is preferred; scanned or image-only pages are rendered at a bounded scale and
passed to RapidOCR with ONNX Runtime. The OCR engine is initialized once and reused.

Extraction produces page text, source regions, confidence, and warnings. The UI presents
this in an editable dialog and only sends the reviewed text to `QuestionService`. OCR text
is never treated as a verified question automatically.

### Question parsing

`QuestionParser` normalizes instructional text, detects whether the request is an
expression, equation, or derivative, and assigns a subject when it is confident. Natural
language that cannot be classified is not forced into the mathematics engine; the
orchestrator returns an explicit unsupported result.

The parsed model preserves raw text separately from normalized text and carries
confidence, warnings, source regions, equations, units, and constraints for future input
types.

### Orchestration

`Orchestrator` selects an engine from the `EngineRegistry` using subject and problem
type. It validates the question, invokes the engine with a `SolveContext`, runs
verification only for solved results, and asks the explanation builder for mode-specific
output.

Failures in optional components must not crash the application. A verifier exception
becomes an unsupported verification result with a note, not a false success.

### Engines

Every engine implements `SolverEngine`:

- `capabilities` declares subjects, problem types, offline availability, AI requirement,
  languages, and limitations.
- `validate` reports reasons a question cannot be handled.
- `solve` returns the common `SolutionResult` contract.
- `health_check` lets the UI report availability.

The mathematics engine handles arithmetic, simplification, single-variable polynomial
equations up to degree four, linear systems, differentiation, integration, and
two-sided limits at finite points and symbolic limits at infinity; exact matrix
operations; and complex-number expressions. Statistics covers
descriptive statistics and simple probability. Chemistry covers formula parsing, molar
mass, balancing, and gram/mole conversion. Physics uses a constrained given/target
syntax with SI conversion. Computer science covers base conversion and a bounded
complexity reference. A curated reference engine supplies source-attributed introductory
biology, history, geography, and literature summaries and is explicitly marked as not
verified. Each engine declares its limitations in `EngineCapabilities`.

Check mode compares only the final answer; Exam Prep generates questions in the
supported syntax and routes them through the same solver and verifier.

### Persistence

`HistoryRepository` uses the standard-library `sqlite3` driver with explicit schema
migrations stored in `PRAGMA user_version`. Every operation opens a short-lived
connection, enables foreign keys and WAL mode, and commits or rolls back as a unit.
Questions and solutions are stored in normalized columns plus the validated
`SolveOutcome` JSON so a saved result can be rendered exactly as it was produced. The
Library is a `saved` flag on a solution, not a second copy.

Deleting a solution removes its question when no other solution references it. Clearing
history removes questions and solutions. Attachments are represented in the schema but
are not copied into the database; document input is not retained after extraction.

### Verification

`VerificationService` dispatches by subject. The mathematics verifier does not call the
solving functions again. It:

- substitutes equation solutions into the original equation and additionally evaluates
  both sides numerically;
- checks a negative discriminant when the engine reports no real solutions;
- compares simplified expressions by numeric sampling and symbolic equivalence;
- checks derivatives using symbolic differentiation and finite-difference estimates of
  the original expression.

Verification records `Verified`, `Partially verified`, `Not independently verified`,
`Verification failed`, or `Unsupported`, plus individual checks. A result is never
upgraded because the engine returned successfully.

### Explanation

`ExplanationBuilder` consumes the actual `SolutionResult` and `VerificationResult`. It does
not calculate. Learn mode exposes the method, all working steps, assumptions, and
warnings. Quick mode limits the working to the essential calculation while preserving
verification status and warnings.

## Data contracts

`ParsedQuestion` separates:

- what the user supplied (`raw_text`, input metadata);
- what was normalized or inferred (`normalized_text`, subject, topic, confidence);
- what was assumed or remains uncertain (`warnings`, `confidence`).

`SolutionResult` carries status, structured final answer, ordered explanation steps,
method, assumptions, warnings, verification, confidence, sources, and processing time.

## Restricted mathematics syntax

`engines/mathematics/parser.py` implements normalization, tokenization, and a
recursive-descent parser. It supports:

- numbers, decimal literals, exact `Fraction` values;
- single-letter variables, `pi`, and the imaginary unit `i`;
- `+ - * / ^`, brackets, implicit multiplication such as `2x` and `3(x + 1)`;
- functions `sin`, `cos`, `tan`, `asin`, `acos`, `atan`, `sqrt`, `exp`, `log`, `ln`,
  `abs`;
- the imaginary unit `i` for exact complex-number expressions;
- equations with one top-level `=`;
- numeric matrix literals are parsed separately by `matrix.py`, bounded to 5 rows and columns;
- Unicode superscripts, minus signs, multiplication signs, division signs, and full-width
  operators.

It rejects unknown names, unknown functions, attribute access, Python keywords used as
code, multiple equations, excessive nesting, oversized literals, and large constant
exponents. The resulting syntax tree is converted directly to SymPy objects. Python
`eval`, `exec`, and `parse_expr` are not used.

## Threading and cancellation

The UI creates a `SolveWorker` or `DocumentWorker` on the Qt thread pool. Worker signals
are delivered to the UI thread. Each worker carries a `threading.Event`; the solve
pipeline and document service check it between stages and pages. Cancellation is
cooperative, which is documented as a residual limitation for long symbolic operations
and a single OCR call.

## Deliberate omissions

The repository does not create empty packages for unimplemented subjects. Modules appear
when their functionality and tests exist. Advanced geometry, differential equations,
interactive graph controls, broader natural-language humanities analysis, Turkish UI
localization, and a signed installer/updater remain follow-on work.
