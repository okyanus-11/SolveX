from __future__ import annotations

import pytest

from solvex.core.exceptions import QuestionParseError
from solvex.engines.mathematics.parser import parse_expression, parse_relation

_MALICIOUS_INPUTS = (
    "__import__('os').system('calc')",
    "os.system('calc')",
    "eval('2+2')",
    "exec('print(1)')",
    "x.__class__.__mro__",
    "open('/etc/passwd').read()",
    "lambda: 1",
    "[i for i in range(10)]",
    "{'a': 1}",
    "x if y else z",
    "1; print('x')",
    "1 and 2",
    "not x",
    "globals()",
    "9^9^9",
    "2^(9^9)",
)


@pytest.mark.parametrize("payload", _MALICIOUS_INPUTS)
def test_code_style_payloads_are_rejected(payload: str) -> None:
    with pytest.raises(QuestionParseError):
        parse_relation(payload)


def test_very_long_expression_is_rejected() -> None:
    with pytest.raises(QuestionParseError):
        parse_expression("x+" * 400 + "x")


def test_deep_nesting_is_rejected() -> None:
    with pytest.raises(QuestionParseError):
        parse_expression("(" * 30 + "x" + ")" * 30)
