"""Compare cleaned resume content against job posting requirements.

This module keeps comparison logic independent from Airflow so it is testable
and reusable outside DAG runtime.
"""

from __future__ import annotations

import re
from collections import Counter
from typing import Any

_TOKEN_RE = re.compile(r"[a-zA-Z][a-zA-Z0-9+.#/-]{1,}")

# Small stopword set to keep baseline matching focused.
_STOPWORDS = {
	"a",
	"able",
	"about",
	"across",
	"aligned",
	"about",
	"an",
	"and",
	"and-or",
	"and",
	"and/or",
	"any",
	"appropriate",
	"are",
	"as",
	"at",
	"background",
	"be",
	"both",
	"by",
	"can",
	"capable",
	"candidate",
	"candidates",
	"collaborate",
	"collaboration",
	"communication",
	"complex",
	"demonstrated",
	"demonstrates",
	"demonstrating",
	"design",
	"develop",
	"developed",
	"developing",
	"do",
	"does",
	"each",
	"ensure",
	"ensuring",
	"etc",
	"experience",
	"familiar",
	"familiarity",
	"for",
	"from",
	"have",
	"how",
	"if",
	"including",
	"in",
	"into",
	"is",
	"it",
	"its",
	"knowledge",
	"maintain",
	"maintaining",
	"multiple",
	"more",
	"of",
	"on",
	"or",
	"other",
	"our",
	"out",
	"per",
	"preferred",
	"problem",
	"problems",
	"professional",
	"relevant",
	"responsible",
	"role",
	"than",
	"that",
	"the",
	"their",
	"there",
	"these",
	"they",
	"this",
	"through",
	"time",
	"to",
	"understanding",
	"using",
	"various",
	"we",
	"well",
	"will",
	"with",
	"within",
	"you",
	"your",
}

_USERNAME_LIKE_RE = re.compile(r"^[a-z]{3,}\d{1,4}$")
_URL_OR_DOMAIN_RE = re.compile(r"(?:https?://|www\.|linkedin\.com|github\.com|gmail\.com|hotmail\.com|outlook\.com)", re.IGNORECASE)
_DOMAIN_SUFFIX_RE = re.compile(r"\.(?:com|net|org|io|dev|co|ai|edu|gov)(?:/|$)", re.IGNORECASE)
_JOB_TITLE_HINTS = {
	"analyst",
	"architect",
	"backend",
	"cloud",
	"consultant",
	"data",
	"designer",
	"developer",
	"devops",
	"engineer",
	"frontend",
	"full",
	"intern",
	"manager",
	"mlops",
	"scientist",
	"software",
	"specialist",
	"stack",
}


def normalize_keyword(value: str) -> str:
	"""Normalize raw keyword-like values before filtering and scoring."""
	cleaned = value.strip().lower()
	cleaned = cleaned.replace("&", "/")
	cleaned = re.sub(r"\s+", " ", cleaned)
	cleaned = re.sub(r"\b(and|or)\s*/\s*(and|or)\b", "and/or", cleaned)
	cleaned = re.sub(r"\b(and|or)\s+(and|or)\b", "and/or", cleaned)
	return cleaned


def is_meaningful_keyword(value: str) -> bool:
	"""Return True when a keyword should be included in scoring and report output."""
	cleaned = normalize_keyword(value)
	if len(cleaned) <= 2:
		return False
	if len(cleaned) >= 40:
		return False
	if "@" in cleaned:
		return False
	if _URL_OR_DOMAIN_RE.search(cleaned):
		return False
	if _DOMAIN_SUFFIX_RE.search(cleaned):
		return False
	if cleaned.count("/") >= 2:
		return False
	if cleaned.count(".") >= 2:
		return False
	if cleaned in _STOPWORDS:
		return False
	if _USERNAME_LIKE_RE.fullmatch(cleaned):
		return False
	if cleaned.replace("/", "") in {"andor", "orand"}:
		return False
	return True


def _extract_resume_identity_tokens(resume_text: str) -> set[str]:
	"""Extract probable personal identifiers from resume header/email to suppress them in keyword output."""
	if not resume_text:
		return set()

	blocked: set[str] = set()

	for email in re.findall(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", resume_text):
		local = email.split("@", maxsplit=1)[0].lower()
		if len(local) >= 3:
			blocked.add(normalize_keyword(local))
		for part in re.split(r"[._+\-]+", local):
			if len(part) >= 3 and part not in _JOB_TITLE_HINTS:
				blocked.add(normalize_keyword(part))

	for line in [line.strip() for line in resume_text.splitlines() if line.strip()][:4]:
		if any(char.isdigit() for char in line):
			continue
		words = re.findall(r"[A-Za-z][A-Za-z'-]{1,}", line)
		if not (1 <= len(words) <= 3):
			continue
		normalized_words = [normalize_keyword(word) for word in words]
		if any(word in _JOB_TITLE_HINTS for word in normalized_words):
			continue
		for word in normalized_words:
			if len(word) >= 3:
				blocked.add(word)

	return blocked


def _remove_identity_tokens(values: list[str], blocked_tokens: set[str]) -> list[str]:
	"""Drop keywords that match or contain probable personal identifier tokens."""
	if not blocked_tokens:
		return values

	filtered: list[str] = []
	for value in values:
		cleaned = normalize_keyword(value)
		if cleaned in blocked_tokens:
			continue
		if any(token in cleaned for token in blocked_tokens if len(token) >= 4):
			continue
		filtered.append(cleaned)
	return filter_meaningful_keywords(filtered)


def filter_meaningful_keywords(values: list[str]) -> list[str]:
	"""Normalize, dedupe, and keep only meaningful keywords preserving first-seen order."""
	seen: set[str] = set()
	filtered: list[str] = []
	for value in values:
		cleaned = normalize_keyword(value)
		if not is_meaningful_keyword(cleaned):
			continue
		if cleaned in seen:
			continue
		seen.add(cleaned)
		filtered.append(cleaned)
	return filtered


def _tokenize(text: str) -> list[str]:
	"""Tokenize text into lowercase keywords, excluding stopwords and filler compounds."""
	tokens = [match.group(0).lower() for match in _TOKEN_RE.finditer(text)]
	return filter_meaningful_keywords(tokens)


def summarize_top_keywords(text: str, limit: int = 25) -> list[str]:
	"""Return the most frequent keywords in descending frequency order."""
	counts = Counter(_tokenize(text))
	return [word for word, _ in counts.most_common(limit)]


def compare_resume_to_postings(
	resume_text: str,
	postings: list[str],
	*,
	top_keywords: int = 40,
) -> dict[str, Any]:
	"""Build a baseline resume/posting comparison summary.

	Returns overlap metrics plus keyword-level hits and gaps that downstream
	report generation can render.
	"""
	if not isinstance(resume_text, str):
		raise TypeError("resume_text must be a string")
	if not isinstance(postings, list) or not all(isinstance(item, str) for item in postings):
		raise TypeError("postings must be a list[str]")

	merged_postings = "\n".join(postings)
	blocked_identity_tokens = _extract_resume_identity_tokens(resume_text)
	resume_keywords = summarize_top_keywords(resume_text, limit=top_keywords)
	posting_keywords = summarize_top_keywords(merged_postings, limit=top_keywords)

	resume_keywords = _remove_identity_tokens(resume_keywords, blocked_identity_tokens)
	posting_keywords = _remove_identity_tokens(posting_keywords, blocked_identity_tokens)

	resume_set = set(resume_keywords)
	posting_set = set(posting_keywords)

	matched = sorted(resume_set & posting_set)
	missing = sorted(posting_set - resume_set)

	denominator = max(len(posting_set), 1)
	match_score = len(matched) / denominator

	return {
		"match_score": round(match_score, 3),
		"matched_keywords": matched,
		"missing_keywords": missing,
		"resume_keywords": resume_keywords,
		"posting_keywords": posting_keywords,
	}


def compare_pipeline_inputs(payload: dict[str, Any]) -> dict[str, Any]:
	"""Attach comparison outputs to pipeline payload and return a copy."""
	postings = payload.get("postings", [])
	resume_text = payload.get("resume_text", "")

	comparison = compare_resume_to_postings(resume_text=resume_text, postings=postings)

	updated_payload = dict(payload)
	updated_payload["comparison"] = comparison
	return updated_payload