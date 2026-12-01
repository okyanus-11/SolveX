# ADR 0001: Use a restricted parser instead of `eval` or `parse_expr`

- Status: Accepted
- Date: 2026-12-01
- Decision owner: SOLVEX

## Context

SOLVEX accepts mathematical text from students. SymPy's `parse_expr` ultimately relies on
Python evaluation, and its documentation warns against using it with unsanitized input.
Calling `eval` or `exec` on user text would give a homework question access to the
application process.

SymPy itself is still the right computation library: it provides exact rational
arithmetic, simplification, equation solving, differentiation, and symbolic equivalence.

## Decision

Build a small mathematical language and parser in
`src/solvex/engines/mathematics/parser.py`.

The parser:

1. normalizes common Unicode mathematical notation;
2. tokenizes only numbers, single-letter names, known constants, allowed operators,
   brackets, and equality;
3. builds an internal syntax tree with bounded length, depth, node count, literal size,
   and constant exponent size;
4. converts the syntax tree directly to SymPy objects.

No user-controlled string reaches Python `eval`, `exec`, `compile`, or SymPy `parse_expr`.

## Consequences

Positive:

- Arbitrary Python syntax cannot execute in the application process.
- Errors can be phrased around mathematics rather than Python internals.
- The grammar is testable and small enough to audit.
- The syntax tree provides an independent numeric evaluator used for verification.

Negative:

- The supported input language is narrower than SymPy's parser. Users cannot paste every
  valid SymPy expression or Python-style construct.
- New notation requires deliberate grammar work and tests.
- Multi-letter variable names are rejected; only single-letter variables and a function
  allowlist are supported.
- Resource limits must be maintained as features grow.

## Alternatives considered

- **SymPy `parse_expr` with a local dict and transformations**: rejected because it still
  evaluates Python syntax and has a history of bypass risks.
- **Python `ast` parsing followed by an allowlist**: rejected because it accepts a much
  larger language than needed and still requires careful conversion.
- **A third-party expression parser**: possible later, but the current grammar is small
  enough to own and test, and adding a dependency would not remove the need for
  resource limits.

## Follow-up work

- Add cancellation or process isolation for expensive symbolic operations.
- Expand the grammar only with explicit tests, including adversarial cases.
- Keep the independent AST evaluator separate from SymPy so verification does not reuse
  the solving path.
