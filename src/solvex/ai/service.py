"""Opt-in OpenAI-compatible AI explanations over an explicit HTTP request.

No API key is stored by SOLVEX. Configuration comes from environment variables, and the
assistant is instructed to explain the already-verified answer rather than replace it.
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass

from solvex.core.models import SolveOutcome


class AIError(ValueError):
    """The optional AI request could not be completed safely."""


@dataclass(frozen=True, slots=True)
class AIConfig:
    base_url: str = ""
    model: str = ""
    api_key: str = ""
    enabled: bool = False
    timeout_seconds: float = 30.0
    status: str = "AI explanation is disabled."

    @classmethod
    def from_environment(cls) -> AIConfig:
        raw_enabled = os.environ.get("SOLVEX_AI_ENABLED", "").strip().lower()
        enabled = raw_enabled in {"1", "true", "yes", "on"}
        base_url = os.environ.get("SOLVEX_AI_BASE_URL", "").strip().rstrip("/")
        model = os.environ.get("SOLVEX_AI_MODEL", "").strip()
        api_key = os.environ.get("SOLVEX_AI_API_KEY", "").strip()
        if not enabled:
            return cls(
                base_url=base_url,
                model=model,
                api_key=api_key,
                enabled=False,
                status="AI explanation is disabled. Set SOLVEX_AI_ENABLED=1 to opt in.",
            )
        if not base_url or not model:
            return cls(
                base_url=base_url,
                model=model,
                api_key=api_key,
                enabled=False,
                status=(
                    "AI explanation is enabled but SOLVEX_AI_BASE_URL or "
                    "SOLVEX_AI_MODEL is missing."
                ),
            )
        problem = _validate_base_url(base_url)
        if problem:
            return cls(
                base_url=base_url,
                model=model,
                api_key=api_key,
                enabled=False,
                status=problem,
            )
        return cls(
            base_url=base_url,
            model=model,
            api_key=api_key,
            enabled=True,
            status=f"AI explanation is available through {urllib.parse.urlparse(base_url).netloc}.",
        )

    @property
    def endpoint(self) -> str:
        return f"{self.base_url.rstrip('/')}/chat/completions"


@dataclass(frozen=True, slots=True)
class AIExplanation:
    text: str
    model: str
    endpoint: str


def _validate_base_url(base_url: str) -> str | None:
    parsed = urllib.parse.urlparse(base_url)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        return "SOLVEX_AI_BASE_URL must be an http or https URL."
    if parsed.username or parsed.password:
        return "SOLVEX_AI_BASE_URL must not contain credentials."
    if parsed.query or parsed.fragment:
        return "SOLVEX_AI_BASE_URL must not contain a query or fragment."
    if parsed.scheme == "http" and parsed.hostname not in {"localhost", "127.0.0.1", "::1"}:
        return "Remote AI endpoints must use https; plain http is allowed only on localhost."
    return None


_SYSTEM_PROMPT = (
    "You are a concise study tutor. Explain the supplied solution in plain language. "
    "Do not change the final answer, invent a different method, or claim that your text "
    "was independently verified. If the answer is unsupported or failed, say so. "
    "Use at most 220 words and avoid unnecessary preamble."
)


class AIExplainer:
    """Explain an existing SolveOutcome without touching the solver result."""

    def __init__(self, config: AIConfig | None = None) -> None:
        self._config = config or AIConfig.from_environment()

    @property
    def available(self) -> bool:
        return self._config.enabled

    @property
    def status(self) -> str:
        return self._config.status

    @property
    def model(self) -> str:
        return self._config.model

    def explain(self, outcome: SolveOutcome) -> AIExplanation:
        if not self.available:
            raise AIError(self._config.status)
        solution = outcome.solution
        question = outcome.question
        verification = solution.verification
        prompt = (
            f"Subject: {question.subject.label if question.subject else 'Unknown'}\n"
            f"Question: {question.raw_text.strip()}\n"
            f"Final answer: {solution.final_answer.display}\n"
            f"Solver status: {solution.status.value}\n"
            f"Verification: {verification.status.value}"
            f"{' — ' + verification.method if verification.method else ''}\n"
            f"Method: {solution.method or 'Not recorded'}\n"
            "Explain how the answer follows from the method. Do not introduce a new "
            "answer or claim that the AI text is verified."
        )
        payload = {
            "model": self._config.model,
            "messages": [
                {"role": "system", "content": _SYSTEM_PROMPT},
                {"role": "user", "content": prompt},
            ],
            "temperature": 0.2,
            "max_tokens": 600,
        }
        headers = {"Content-Type": "application/json", "Accept": "application/json"}
        if self._config.api_key:
            headers["Authorization"] = f"Bearer {self._config.api_key}"
        request = urllib.request.Request(
            self._config.endpoint,
            data=json.dumps(payload).encode("utf-8"),
            headers=headers,
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=self._config.timeout_seconds) as response:
                raw = response.read(2_000_000)
        except urllib.error.HTTPError as error:
            raise AIError(f"The AI endpoint returned HTTP {error.code}.") from error
        except urllib.error.URLError as error:
            raise AIError("The AI endpoint could not be reached.") from error
        except TimeoutError as error:
            raise AIError("The AI endpoint timed out.") from error

        try:
            data = json.loads(raw.decode("utf-8"))
            content = data["choices"][0]["message"]["content"]
        except (UnicodeDecodeError, json.JSONDecodeError, KeyError, IndexError, TypeError) as error:
            raise AIError("The AI endpoint returned an unexpected response.") from error
        if not isinstance(content, str) or not content.strip():
            raise AIError("The AI endpoint returned an empty explanation.")
        text = content.strip()
        if len(text) > 12_000:
            text = text[:12_000].rstrip() + "\n[AI text truncated]"
        return AIExplanation(
            text=text,
            model=self._config.model,
            endpoint=urllib.parse.urlparse(self._config.base_url).netloc,
        )
