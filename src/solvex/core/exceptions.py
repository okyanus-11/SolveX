"""Domain exceptions with messages suitable for display to students."""

from __future__ import annotations


class SolvexError(Exception):
    """Base class for expected SOLVEX failures."""


class QuestionParseError(SolvexError):
    """The supplied text could not be interpreted as a mathematical question."""


class SolveCancelled(SolvexError):
    """A cooperative cancellation was requested."""


class UnsupportedModeError(SolvexError):
    """The requested assistance mode is not implemented."""
