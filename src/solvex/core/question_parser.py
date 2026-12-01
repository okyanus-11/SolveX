"""Turn raw user text into a typed, conservative question interpretation."""

from __future__ import annotations

import re

from solvex.core.exceptions import QuestionParseError
from solvex.core.models import ParsedQuestion, ProblemType, Subject

MAX_QUESTION_LENGTH = 2000

_TURKISH_CHARACTERS = set("çğıöşüÇĞİÖŞÜ")

_PREFIX_PATTERNS = (
    re.compile(
        r"^(?:please\s+)?solve\b(?:\s+for\s+([a-zA-Z]))?\s*[:\-]?\s*",
        re.IGNORECASE,
    ),
    re.compile(
        r"^(?:please\s+)?(?:calculate|compute|evaluate|simplify|expand|"
        r"work\s+out)\b(?:\s+the)?(?:\s+value\s+of)?\s*[:\-]?\s*",
        re.IGNORECASE,
    ),
    re.compile(r"^(?:what\s+is|what's|how\s+much\s+is)\b\s*", re.IGNORECASE),
    re.compile(r"^(?:find|determine)\b(?:\s+the)?\s*", re.IGNORECASE),
    re.compile(r"^if\s+", re.IGNORECASE),
)

_DERIVATIVE_PREFIX = re.compile(
    r"^(?:the\s+)?(?:derivative\s+of|differentiate)\s+(.+)$",
    re.IGNORECASE | re.DOTALL,
)
_DDX_PREFIX = re.compile(r"^d\s*/\s*d([a-zA-Z])\s+(.+)$", re.IGNORECASE | re.DOTALL)
_RESPECT_TO_SUFFIX = re.compile(r"\s+with\s+respect\s+to\s+([a-zA-Z])\s*[?.!]*$", re.IGNORECASE)

_ALLOWED_MATH_CHARACTERS = re.compile(r"^[0-9A-Za-z\s+\-*/^().=π²³⁴⁵⁶⁷⁸⁹⁰¹]+$")


class QuestionParser:
    """Conservative parser that does not force natural language into a solver."""

    def parse(self, text: str, subject_hint: Subject | None = None) -> ParsedQuestion:
        raw_text = text.strip()
        if not raw_text:
            raise QuestionParseError("Enter a question first.")
        if len(raw_text) > MAX_QUESTION_LENGTH:
            raise QuestionParseError(
                f"This question is too long. The limit is {MAX_QUESTION_LENGTH} characters."
            )

        cleaned = " ".join(raw_text.split())
        language = "tr" if any(character in _TURKISH_CHARACTERS for character in cleaned) else "en"

        math_text, problem_type, topic, unknown_hint = self._interpret(cleaned)

        subject = subject_hint
        confidence = 0.99 if subject_hint is not None else 0.0
        if subject is None and self._looks_mathematical(math_text):
            subject = Subject.MATHEMATICS
            confidence = 0.92
        if subject is None:
            confidence = 0.25

        warnings: list[str] = []
        equations = [math_text] if problem_type is ProblemType.EQUATION else []
        unknowns = [unknown_hint] if unknown_hint else []

        return ParsedQuestion(
            raw_text=raw_text,
            normalized_text=math_text,
            language=language,
            subject=subject,
            topic=topic,
            problem_type=problem_type,
            equations=equations,
            unknowns=unknowns,
            confidence=confidence,
            warnings=warnings,
        )

    def _interpret(self, text: str) -> tuple[str, ProblemType, str | None, str | None]:
        working = text

        # Strip common instructional language before recognizing mathematical syntax.
        changed = True
        solve_variable: str | None = None
        while changed:
            changed = False
            for pattern in _PREFIX_PATTERNS:
                match = pattern.match(working)
                if match and match.group(0):
                    captured = match.group(1) if match.re.groups else None
                    if captured:
                        solve_variable = captured
                    working = working[match.end() :].strip()
                    changed = True
                    break

        # Derivative requests have their own grammar and variable.
        derivative_match = _DERIVATIVE_PREFIX.match(working)
        if derivative_match:
            expression = derivative_match.group(1).strip()
            variable = solve_variable or "x"
            respect_match = _RESPECT_TO_SUFFIX.search(expression)
            if respect_match:
                variable = respect_match.group(1)
                expression = expression[: respect_match.start()].strip()
            expression = self._strip_trailing_punctuation(expression)
            return expression, ProblemType.DERIVATIVE, "Differentiation", variable

        ddx_match = _DDX_PREFIX.match(working)
        if ddx_match:
            variable = ddx_match.group(1)
            expression = self._strip_trailing_punctuation(ddx_match.group(2).strip())
            return expression, ProblemType.DERIVATIVE, "Differentiation", variable

        working = self._strip_trailing_punctuation(working)

        if "=" in working:
            return working, ProblemType.EQUATION, "Equations", solve_variable

        topic = "Arithmetic"
        if any(character.isalpha() for character in working):
            topic = "Algebra"
        return working, ProblemType.EXPRESSION, topic, solve_variable

    def _strip_trailing_punctuation(self, text: str) -> str:
        value = re.sub(r"[?.!]+\s*$", "", text.strip())
        value = value.rstrip()
        if value.endswith("="):
            value = value[:-1].rstrip()
        return value

    def _looks_mathematical(self, text: str) -> bool:
        candidate = text.strip()
        if not candidate:
            return False
        if not _ALLOWED_MATH_CHARACTERS.match(candidate):
            return False
        has_digit = any(character.isdigit() for character in candidate)
        has_operator = any(operator in candidate for operator in "+-*/^=")
        if has_operator:
            return True
        if has_digit and not any(character.isspace() for character in candidate):
            return True
        return bool(re.fullmatch(r"[0-9.\s]+", candidate))
