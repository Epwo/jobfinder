import logging

import requests

from .base import BaseScraper, Job

log = logging.getLogger(__name__)

BASE_URL = "https://api.lever.co/v0/postings/{slug}?mode=json"


class LeverScraper(BaseScraper):
    def fetch_jobs(self) -> list[Job]:
        slug = self.config["slug"]
        url = BASE_URL.format(slug=slug)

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
                )
            )

        log.info(f"  [{self.company_name}] fetched {len(jobs)} jobs from Lever")
        return jobs
