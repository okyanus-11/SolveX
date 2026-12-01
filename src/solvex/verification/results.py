"""Shared helpers for verification outcomes."""

from __future__ import annotations

from collections.abc import Sequence

from solvex.core.models import (
    CheckOutcome,
    VerificationCheck,
    VerificationResult,
    VerificationStatus,
)


def summarize_verification(
    checks: Sequence[VerificationCheck],
    *,
    method: str | None,
    notes: Sequence[str] = (),
) -> VerificationResult:
    """Derive the overall verdict from individual checks.

    A failure always wins. A mix of passes and skipped/inconclusive checks is partial, not
    verified.
    """

    outcomes = {check.outcome for check in checks}
    if CheckOutcome.FAIL in outcomes:
        status = VerificationStatus.FAILED
    elif not checks or CheckOutcome.PASS not in outcomes:
        status = VerificationStatus.UNSUPPORTED
    elif outcomes & {CheckOutcome.SKIP, CheckOutcome.WARN}:
        status = VerificationStatus.PARTIAL
    else:
        status = VerificationStatus.VERIFIED

    return VerificationResult(
        status=status,
        method=method,
        checks=list(checks),
        notes=list(notes),
    )
