import logging

import requests
from bs4 import BeautifulSoup

from .base import BaseScraper, Job

log = logging.getLogger(__name__)

API_URL = "https://api.lever.co/v0/postings/{slug}?mode=json"
HOSTED_URL = "https://jobs.lever.co/{slug}?mode=json"


def _extract_text(posting: dict) -> str:
    """Combine description + requirement lists into plain text for filtering."""
    parts = [posting.get("description", ""), posting.get("additional", "")]
    for lst in posting.get("lists", []):
        parts.append(lst.get("content", ""))
    html = " ".join(filter(None, parts))
    return BeautifulSoup(html, "html.parser").get_text(" ")


class LeverScraper(BaseScraper):
    def fetch_jobs(self) -> list[Job]:
        slug = self.config["slug"]
        url = API_URL.format(slug=slug)

        response = requests.get(url, timeout=15)
        if response.status_code == 404:
            # Some companies restrict the public API — fall back to the hosted board
            log.debug("[%s] Public API returned 404, trying hosted board URL", self.company_name)
            url = HOSTED_URL.format(slug=slug)
            response = requests.get(url, timeout=15)
        response.raise_for_status()

        jobs = []
        for posting in response.json():
            categories = posting.get("categories", {})
            jobs.append(
                Job(
                    id=f"lever_{slug}_{posting['id']}",
                    company=self.company_name,
                    title=posting["text"],
                    location=categories.get("location", ""),
                    url=posting["hostedUrl"],
                    department=categories.get("team"),
                    description=_extract_text(posting),
                )
            )

        log.info(f"  [{self.company_name}] fetched {len(jobs)} jobs from Lever")
        return jobs
