"""Turn raw user text into a typed, conservative question interpretation."""

from __future__ import annotations

import re

from solvex.core.exceptions import QuestionParseError
from solvex.core.models import ParsedQuestion, ProblemType, Subject

MAX_QUESTION_LENGTH = 2000

_TURKISH_CHARACTERS = set("çğıöşüÇĞİÖŞÜ")

_PREFIX_PATTERNS = (
    re.compile(r"^(?:please\s+)?balance\s+", re.IGNORECASE),
    re.compile(r"^(?:please\s+)?convert\s+", re.IGNORECASE),
    re.compile(
        r"^(?:please\s+)?solve\s+(?:the\s+)?(?:following\s+)?system"
        r"(?:\s+of\s+(?:linear\s+)?equations)?\s*[:\-]?\s*",
        re.IGNORECASE,
    ),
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
_DEFINITE_INTEGRAL = re.compile(
    r"^(?:the\s+)?(?:definite\s+)?integral\s+from\s+(?P<lower>.+?)\s+to\s+"
    r"(?P<upper>.+?)\s+of\s+(?P<body>.+)$",
    re.IGNORECASE | re.DOTALL,
)
_INDEFINITE_INTEGRAL = re.compile(
    r"^(?:the\s+)?(?:(?:indefinite\s+)?integral\s+of|integrate|antiderivative\s+of)\s+"
    r"(?P<body>.+)$",
    re.IGNORECASE | re.DOTALL,
)
_LIMIT = re.compile(
    r"^(?:the\s+)?limit\s+of\s+(?P<expression>.+?)\s+as\s+(?P<variable>[a-zA-Z])\s*"
    r"(?:->|→|approaches|to)\s*(?P<point>.+)$",
    re.IGNORECASE | re.DOTALL,
)
_DIFFERENTIAL_SUFFIX = re.compile(r"\s*d([a-zA-Z])\s*$", re.IGNORECASE)
_MATRIX_REQUEST = re.compile(
    r"^(?P<operation>determinant|det|inverse|transpose|trace)\s+(?:of\s+)?(?P<body>\[\[.*\]\])$",
    re.IGNORECASE | re.DOTALL,
)

_ALLOWED_MATH_CHARACTERS = re.compile(r"^[0-9A-Za-z\s+\-*/^().=;π²³⁴⁵⁶⁷⁸⁹⁰¹]+$")

_SUBJECT_PATTERNS = (
    (
        Subject.STATISTICS,
        re.compile(
            r"\b(mean|average|median|mode|variance|standard\s+deviation|"
            r"range\s+(?:of|for)|probability|combinations?|permutations?)\b",
            re.IGNORECASE,
        ),
        "Statistics",
    ),
    (
        Subject.CHEMISTRY,
        re.compile(
            r"\b(molar\s+mass|balance|mol(?:e|es)?|stoichiometry|chemical|reaction)\b|"
            r"\b[A-Z][a-z]?\d*(?:\([A-Za-z0-9()]+\))?[A-Za-z0-9()]*\s*"
            r"(?:\+\s*[A-Z][A-Za-z0-9()]*\s*)*->",
            re.IGNORECASE,
        ),
        "Chemistry",
    ),
    (
        Subject.PHYSICS,
        re.compile(
            r"\b(speed|velocity|acceleration|force|mass|weight|work|power|energy|"
            r"density|voltage|current|resistance|momentum|pressure)\b",
            re.IGNORECASE,
        ),
        "Physics",
    ),
    (
        Subject.COMPUTER_SCIENCE,
        re.compile(
            r"\b(binary|hexadecimal|hex|octal|decimal|base\s*\d+|big\s*o|"
            r"time\s+complexity|algorithm|sorting|searching)\b",
            re.IGNORECASE,
        ),
        "Computer science",
    ),
    (
        Subject.BIOLOGY,
        re.compile(
            r"\b(photosynthesis|cellular respiration|mitosis|meiosis|dna|enzyme|"
            r"homeostasis|natural selection|circulatory|biology|chlorophyll|glycolysis|"
            r"cell structure|organelles|genetics|allele|ecosystem|food web)\b",
            re.IGNORECASE,
        ),
        "Biology",
    ),
    (
        Subject.HISTORY,
        re.compile(
            r"\b(world war|french revolution|industrial revolution|cold war|"
            r"treaty of versailles|renaissance|history|ottoman|bastille|second world war|wwii)\b",
            re.IGNORECASE,
        ),
        "History",
    ),
    (
        Subject.GEOGRAPHY,
        re.compile(
            r"\b(water cycle|plate tectonics|climate zones?|erosion|capital of|"
            r"geography|river|mountain|volcano|earthquakes?|drainage basin|watershed)\b",
            re.IGNORECASE,
        ),
        "Geography",
    ),
    (
        Subject.LITERATURE,
        re.compile(
            r"\b(hamlet|macbeth|romeo and juliet|pride and prejudice|1984|"
            r"to kill a mockingbird|metaphor|simile|literature|shakespeare|orwell|"
            r"austen|theme|symbolism|dramatic irony|personification|alliteration)\b",
            re.IGNORECASE,
        ),
        "Literature",
    ),
)

_PHYSICS_CONTEXT = re.compile(
    r"\b(given|m/s|m/s\^2|kg|newton|joule|watt|volt|ampere|ohm|Ω|pascal)\b",
    re.IGNORECASE,
)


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

        separate_parts = [part.strip() for part in re.split(r"[\r\n;]+", raw_text) if part.strip()]
        if sum("=" in part for part in separate_parts) >= 2:
            cleaned = "; ".join(" ".join(part.split()) for part in separate_parts)
        else:
            cleaned = " ".join(raw_text.split())
        language = "tr" if any(character in _TURKISH_CHARACTERS for character in cleaned) else "en"

        math_text, problem_type, topic, unknown_hint, parameters = self._interpret(cleaned)

        subject = subject_hint
        confidence = 0.99 if subject_hint is not None else 0.0
        if subject is None and problem_type in (
            ProblemType.DERIVATIVE,
            ProblemType.INTEGRAL,
            ProblemType.LIMIT,
            ProblemType.MATRIX,
        ):
            subject = Subject.MATHEMATICS
            confidence = 0.96
        if subject is None:
            detected = self._detect_subject(raw_text, math_text)
            if detected is not None:
                subject, detected_topic = detected
                topic = detected_topic
                confidence = 0.86
                if problem_type in (ProblemType.EQUATION, ProblemType.SYSTEM):
                    problem_type = ProblemType.EXPRESSION
        if subject is None and self._looks_mathematical(math_text):
            subject = Subject.MATHEMATICS
            confidence = 0.92
        if subject is None:
            confidence = 0.25

        warnings: list[str] = []
        if problem_type is ProblemType.SYSTEM:
            equations = [part.strip() for part in math_text.split(";") if part.strip()]
        elif problem_type is ProblemType.EQUATION:
            equations = [math_text]
        else:
            equations = []
        unknowns = [unknown_hint] if unknown_hint else []

        return ParsedQuestion(
            raw_text=raw_text,
            normalized_text=math_text,
            language=language,
            subject=subject,
            topic=topic,
            problem_type=problem_type,
            equations=equations,
            parameters=parameters,
            unknowns=unknowns,
            confidence=confidence,
            warnings=warnings,
        )

    def _interpret(
        self, text: str
    ) -> tuple[str, ProblemType, str | None, str | None, dict[str, str]]:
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

        working = self._strip_trailing_punctuation(working)
        matrix_match = _MATRIX_REQUEST.match(working)
        if matrix_match:
            operation = matrix_match.group("operation").lower()
            if operation == "det":
                operation = "determinant"
            return (
                matrix_match.group("body"),
                ProblemType.MATRIX,
                "Matrices",
                None,
                {"operation": operation},
            )
        special = self._interpret_calculus(working)
        if special is not None:
            return special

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
            return expression, ProblemType.DERIVATIVE, "Differentiation", variable, {}

        ddx_match = _DDX_PREFIX.match(working)
        if ddx_match:
            variable = ddx_match.group(1)
            expression = self._strip_trailing_punctuation(ddx_match.group(2).strip())
            return expression, ProblemType.DERIVATIVE, "Differentiation", variable, {}

        if "=" in working:
            equations = [part.strip() for part in working.split(";") if part.strip()]
            if len(equations) >= 2 and all("=" in part for part in equations):
                return (
                    "; ".join(equations),
                    ProblemType.SYSTEM,
                    "Systems of equations",
                    solve_variable,
                    {},
                )
            return working, ProblemType.EQUATION, "Equations", solve_variable, {}

        topic = "Arithmetic"
        if any(character.isalpha() for character in working):
            topic = "Algebra"
        return working, ProblemType.EXPRESSION, topic, solve_variable, {}

    def _interpret_calculus(
        self, text: str
    ) -> tuple[str, ProblemType, str, str, dict[str, str]] | None:
        """Recognize integration and limit requests before ordinary algebra."""

        definite = _DEFINITE_INTEGRAL.match(text)
        if definite:
            expression, variable = self._split_integral_body(definite.group("body"))
            if expression is None:
                return None
            return (
                expression,
                ProblemType.INTEGRAL,
                "Definite integration",
                variable,
                {
                    "variable": variable,
                    "lower": definite.group("lower").strip(),
                    "upper": definite.group("upper").strip(),
                },
            )

        indefinite = _INDEFINITE_INTEGRAL.match(text)
        if indefinite:
            expression, variable = self._split_integral_body(indefinite.group("body"))
            if expression is None:
                return None
            return (
                expression,
                ProblemType.INTEGRAL,
                "Integration",
                variable,
                {"variable": variable},
            )

        limit = _LIMIT.match(text)
        if limit:
            expression = self._strip_trailing_punctuation(limit.group("expression").strip())
            variable = limit.group("variable")
            return (
                expression,
                ProblemType.LIMIT,
                "Limits",
                variable,
                {
                    "variable": variable,
                    "point": self._strip_trailing_punctuation(limit.group("point").strip()),
                },
            )
        return None

    def _split_integral_body(self, body: str) -> tuple[str | None, str]:
        expression = body.strip()
        respect = _RESPECT_TO_SUFFIX.search(expression)
        variable = "x"
        if respect:
            variable = respect.group(1)
            expression = expression[: respect.start()].strip()
        differential = _DIFFERENTIAL_SUFFIX.search(expression)
        if differential:
            variable = differential.group(1)
            expression = expression[: differential.start()].strip()
        expression = self._strip_trailing_punctuation(expression)
        if not expression:
            return None, variable
        return expression, variable

    def _strip_trailing_punctuation(self, text: str) -> str:
        value = re.sub(r"[?.!]+\s*$", "", text.strip())
        value = value.rstrip()
        if value.endswith("="):
            value = value[:-1].rstrip()
        return value

    def _detect_subject(self, raw_text: str, normalized_text: str) -> tuple[Subject, str] | None:
        candidate = f"{raw_text}\n{normalized_text}"
        for subject, pattern, topic in _SUBJECT_PATTERNS:
            if not pattern.search(candidate):
                continue
            if subject is Subject.PHYSICS and not _PHYSICS_CONTEXT.search(candidate):
                continue
            return subject, topic
        return None

    def _looks_mathematical(self, text: str) -> bool:
        candidate = text.strip()
        if not candidate:
            return False
        if not _ALLOWED_MATH_CHARACTERS.match(candidate):
            return False
        if ";" in candidate:
            return all("=" in part and part.strip() for part in candidate.split(";"))
        has_digit = any(character.isdigit() for character in candidate)
        has_operator = any(operator in candidate for operator in "+-*/^=")
        if has_operator:
            return True
        if has_digit and not any(character.isspace() for character in candidate):
            return True
        return bool(re.fullmatch(r"[0-9.\s]+", candidate))
