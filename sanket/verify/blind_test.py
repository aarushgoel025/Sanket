"""Blind guessing test filter for benchmark tasks.

Evaluates whether questions can be answered without the visual signage context
(detecting language prior bias). Tasks where a blind model guesses the correct
answer at or above the threshold are rejected with reason 'blind_test_fail'.
"""

import os
import re
import time
from typing import Any, Protocol

import httpx
import numpy as np
from dotenv import load_dotenv

from sanket.config import ModelProfile
from sanket.schema import ANSWER_OPTIONS, Answer, Task


class BlindAdapter(Protocol):
    """Protocol for model adapters supporting text-only querying."""

    def predict(self, prompt: str) -> str:
        """Query the model with a prompt and return the text output."""
        ...


def format_blind_prompt(question: str, options: list[Answer] | list[str]) -> str:
    """Format prompt for blind testing without image or visual description.

    Args:
        question: Question text naming the destination.
        options: Ordered list of allowed answer choices.

    Returns:
        Formatted prompt string.
    """
    options_str = ", ".join(str(opt) for opt in options)
    return (
        "You are looking at a signboard. Answer the question using only the board.\n"
        f"Question: {question}\n"
        f"Options: {options_str}\n"
        "Reply with exactly one line: ANSWER: <OPTION>"
    )


def parse_blind_answer(raw_reply: str) -> Answer | None:
    """Parse answer choice from raw model response text.

    Args:
        raw_reply: Raw text output from model.

    Returns:
        Parsed Answer option, or None if unparseable.
    """
    if not raw_reply:
        return None

    # First look for standard ANSWER: <OPTION> format
    match = re.search(r"ANSWER:\s*([A-Za-z_]+)", raw_reply, re.IGNORECASE)
    if match:
        candidate = match.group(1).strip().upper()
        if candidate in ANSWER_OPTIONS:
            return candidate  # type: ignore[return-value]

    # Fallback to searching for exact option tokens
    for token in raw_reply.strip().split():
        clean_token = token.strip(".,;:()[]\"'").upper()
        if clean_token in ANSWER_OPTIONS:
            return clean_token  # type: ignore[return-value]

    return None


class FakeBlindAdapter:
    """Synthetic model adapter for deterministic hermetic testing."""

    def __init__(
        self,
        mode: str = "random",
        fixed_choice: str = "AHEAD",
        rng: np.random.Generator | None = None,
        responses: list[str] | None = None,
    ) -> None:
        """Initialize fake adapter.

        Args:
            mode: 'random', 'oracle', 'fixed', or 'sequence'.
            fixed_choice: Choice returned when mode is 'fixed'.
            rng: Seeded random generator for 'random' mode.
            responses: Predefined responses for 'sequence' mode.
        """
        self.mode = mode
        self.fixed_choice = fixed_choice
        self.rng = rng or np.random.default_rng(42)
        self.responses = list(responses) if responses else []
        self._seq_idx = 0
        self.active_gold: str | None = None

    def predict(self, prompt: str) -> str:
        """Generate fake response based on configured mode."""
        if self.mode == "oracle" and self.active_gold is not None:
            return f"ANSWER: {self.active_gold}"
        if self.mode == "fixed":
            return f"ANSWER: {self.fixed_choice}"
        if self.mode == "sequence" and self.responses:
            resp = self.responses[self._seq_idx % len(self.responses)]
            self._seq_idx += 1
            return resp

        # Default random guessing across answer set
        idx = int(self.rng.integers(0, len(ANSWER_OPTIONS)))
        return f"ANSWER: {ANSWER_OPTIONS[idx]}"

    def __call__(self, prompt: str) -> str:
        """Allow calling adapter directly as a function."""
        return self.predict(prompt)


def run_blind_test(
    task: Task,
    adapter: Any,
    samples: int = 3,
    threshold: float = 0.67,
) -> tuple[bool, float, list[str]]:
    """Evaluate task against a blind model to detect language prior guessing bias.

    Args:
        task: Benchmark task to evaluate.
        adapter: Model adapter providing predict(prompt) or callable.
        samples: Number of blind sample queries (default 3).
        threshold: Rejection threshold for guessing accuracy (default 0.67).

    Returns:
        Tuple of (is_passed, correct_rate, raw_sample_replies).
        is_passed is True if task passes (correct_rate < threshold).
        is_passed is False if task fails blind test (correct_rate >= threshold).
    """
    if samples <= 0:
        return True, 0.0, []

    # If adapter is FakeBlindAdapter with oracle mode, set target gold
    if hasattr(adapter, "active_gold"):
        adapter.active_gold = str(task.gold)

    prompt = format_blind_prompt(task.question, task.options)
    replies: list[str] = []
    correct_count = 0

    for _ in range(samples):
        if hasattr(adapter, "predict") and callable(adapter.predict):
            raw = str(adapter.predict(prompt))
        elif hasattr(adapter, "answer") and callable(adapter.answer):
            raw = str(adapter.answer(prompt))
        elif callable(adapter):
            raw = str(adapter(prompt))
        else:
            raise TypeError(f"Adapter {type(adapter)} must provide predict() or be callable.")

        replies.append(raw)
        parsed = parse_blind_answer(raw)
        if parsed == task.gold:
            correct_count += 1

    correct_rate = float(correct_count / samples)
    is_passed = correct_rate < threshold

    # Update receipt audit fields
    task.receipt.blind_correct_rate = round(correct_rate, 4)
    task.receipt.blind_rejected = not is_passed

    return is_passed, round(correct_rate, 4), replies


class ModelBlindAdapter:
    """Text-only blind model adapter calling a real configured LLM with zero image context."""

    def __init__(self, profile: ModelProfile) -> None:
        """Initialize blind-test adapter from a configured ModelProfile."""
        load_dotenv(override=False)
        self.profile = profile
        self.model_id = profile.model_id
        self.adapter_type = profile.adapter.strip().lower()
        self._client: httpx.Client | None = None

    def _get_client(self) -> httpx.Client:
        if self._client is None or self._client.is_closed:
            self._client = httpx.Client(timeout=30.0)
        return self._client

    def _resolve_key(self) -> str:
        if self.profile.api_key_env:
            val = os.environ.get(self.profile.api_key_env)
            if val:
                return val
        if self.adapter_type == "gemini":
            key = os.environ.get("GEMINI_API_KEY")
            if not key:
                raise ValueError("GEMINI_API_KEY missing for live blind test.")
            return key
        base = (self.profile.base_url or "").lower()
        if "mistral.ai" in base or self.adapter_type == "mistral":
            key = os.environ.get("MISTRAL_API_KEY")
        else:
            key = os.environ.get("OPENROUTER_API_KEY") or os.environ.get("OPENAI_API_KEY")
        if not key:
            raise ValueError(f"API key missing for blind model '{self.profile.name}'.")
        return key

    def predict(self, prompt: str) -> str:
        """Query text-only LLM using strictly the image-free blind prompt."""
        key = self._resolve_key()
        if self.adapter_type == "gemini":
            from google import genai

            client = genai.Client(api_key=key)
            resp = client.models.generate_content(model=self.profile.model_id, contents=[prompt])
            return resp.text or ""

        base_url = (
            self.profile.base_url
            or (
                "https://api.mistral.ai/v1"
                if self.adapter_type == "mistral"
                else "https://openrouter.ai/api/v1"
            )
        ).rstrip("/")
        headers = {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}
        payload = {
            "model": self.profile.model_id,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.7,
            "max_tokens": 32,
        }
        client = self._get_client()
        max_retries = 4
        for attempt in range(max_retries):
            try:
                resp = client.post(f"{base_url}/chat/completions", json=payload, headers=headers)
                if resp.status_code in (429, 500, 502, 503, 504) and attempt < max_retries - 1:
                    time.sleep(min(2.0**attempt, 8.0))
                    continue
                resp.raise_for_status()
                data = resp.json()
                return data["choices"][0]["message"]["content"] or ""
            except httpx.TransportError:
                if attempt < max_retries - 1:
                    time.sleep(min(2.0**attempt, 8.0))
                    continue
                raise
        raise RuntimeError(f"Blind test request failed after {max_retries} attempts.")


__all__ = [
    "BlindAdapter",
    "FakeBlindAdapter",
    "ModelBlindAdapter",
    "format_blind_prompt",
    "parse_blind_answer",
    "run_blind_test",
]
