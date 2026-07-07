from __future__ import annotations

import json
import re
from collections import Counter
from typing import Protocol

from anthropic import Anthropic

from app.models.analysis import RootCauseAnalysis
from app.prompts.root_cause_analysis import build_root_cause_analysis_prompt

_STOPWORDS = {
    "the",
    "a",
    "an",
    "and",
    "or",
    "to",
    "of",
    "in",
    "on",
    "at",
    "was",
    "were",
    "is",
    "are",
    "it",
    "its",
    "this",
    "that",
    "with",
    "for",
    "by",
    "from",
    "near",
    "during",
}
_WORD_PATTERN = re.compile(r"[a-z0-9]+")


class RootCauseAnalysisClient(Protocol):
    def analyze(self, scenario_descriptions: list[str]) -> RootCauseAnalysis: ...


class HeuristicRootCauseAnalysisClient:
    """Deterministic, offline root-cause summarizer.

    Extracts the non-stopword tokens shared most often across a cluster's
    scenario descriptions to approximate the common thread an LLM would
    identify, without a network call or API key. Swappable behind
    `RootCauseAnalysisClient` for a hosted LLM in production.
    """

    def analyze(self, scenario_descriptions: list[str]) -> RootCauseAnalysis:
        token_counts: Counter[str] = Counter()
        for description in scenario_descriptions:
            tokens = {
                token
                for token in _WORD_PATTERN.findall(description.lower())
                if token not in _STOPWORDS
            }
            token_counts.update(tokens)

        report_count = len(scenario_descriptions)
        # Sort by (-count, term) rather than relying on Counter.most_common()'s
        # tie order, which follows insertion order from a set() comprehension
        # and is therefore subject to hash-seed randomization across processes.
        ranked_terms = sorted(token_counts.items(), key=lambda item: (-item[1], item[0]))
        shared_terms = [term for term, count in ranked_terms if count > 1][:3]
        top_terms = shared_terms or [term for term, _ in ranked_terms[:3]]
        theme = ", ".join(top_terms) if top_terms else "no shared terms"

        return RootCauseAnalysis(
            summary=f"{report_count} recurring report(s) sharing the theme: {theme}.",
            likely_root_cause=(
                f"Repeated occurrences centered on '{top_terms[0]}'"
                if top_terms
                else "No dominant shared cause identified across these reports."
            ),
            contributing_factors=top_terms
            or ["insufficient shared vocabulary to isolate a factor"],
            recommended_action=(
                "Escalate for engineering triage given recurrence across multiple reports."
                if report_count > 1
                else "Monitor for recurrence; a single report is insufficient to confirm a pattern."
            ),
        )


class AnthropicRootCauseAnalysisClient:
    """Uses an Anthropic model to perform structured root-cause analysis over a
    cluster of recurring scenario reports, returning a strict JSON schema."""

    def __init__(self, api_key: str, model: str) -> None:
        self._client = Anthropic(api_key=api_key)
        self._model = model

    def analyze(self, scenario_descriptions: list[str]) -> RootCauseAnalysis:
        prompt = build_root_cause_analysis_prompt(scenario_descriptions)
        response = self._client.messages.create(
            model=self._model,
            max_tokens=1024,
            messages=[{"role": "user", "content": prompt}],
        )
        payload = json.loads(response.content[0].text)
        return RootCauseAnalysis.model_validate(payload)
