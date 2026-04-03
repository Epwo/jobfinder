"""
Relevance filtering: keeps jobs that match the target profile.
  - Role: data science / ML / AI engineering titles
  - Seniority: descriptions must not explicitly require 4+ years of experience
"""

import logging
import re

from .scrapers.base import Job

log = logging.getLogger(__name__)

# Title must contain at least one of these (case-insensitive)
ROLE_KEYWORDS = [
    "data scientist",
    "data science",
    "machine learning",
    r"\bml\b",
    r"\bai\b",
    "artificial intelligence",
    "deep learning",
    "nlp",
    "computer vision",
    "mlops",
    "data analyst",
    "analytics engineer",
    "research scientist",
    "applied scientist",
    "llm",
    "generative ai",
    "gen ai",
]

_ROLE_RE = re.compile("|".join(ROLE_KEYWORDS), re.IGNORECASE)

# Matches "X years", "X+ years", "X to Y years", "X-Y years" of experience
# Captures the minimum (first) number
_EXP_RE = re.compile(
    r"(\d+)\s*(?:\+|to|-)\s*\d*\s*(?:years?|ans?|yr s?)\s*(?:of\s+)?(?:experience|exp|xp)?",
    re.IGNORECASE,
)
# Also matches plain "X years of experience" without a range
_EXP_PLAIN_RE = re.compile(
    r"(\d+)\+?\s*(?:years?|ans?|yrs?)\s+(?:of\s+)?experience",
    re.IGNORECASE,
)

MAX_YEARS = 4  # exclude jobs that require >= this many years


def is_relevant_role(job: Job) -> bool:
    return bool(_ROLE_RE.search(job.title))


def is_junior_enough(job: Job) -> bool:
    """
    Return False only when the description *explicitly* states a minimum
    experience of MAX_YEARS or more. When in doubt, include the job.
    """
    text = job.description or ""
    if not text:
        return True

    for pattern in (_EXP_RE, _EXP_PLAIN_RE):
        for match in pattern.finditer(text):
            min_years = int(match.group(1))
            if min_years >= MAX_YEARS:
                log.debug(
                    "  Filtered out '%s' @ %s — requires %d+ years",
                    job.title, job.company, min_years,
                )
                return False

    return True


def is_matching(job: Job) -> bool:
    return is_relevant_role(job) and is_junior_enough(job)
