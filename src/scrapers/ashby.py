import logging

import requests
from bs4 import BeautifulSoup

from .base import BaseScraper, Job

log = logging.getLogger(__name__)

BASE_URL = "https://api.ashbyhq.com/posting-api/job-board/{slug}"


class AshbyScraper(BaseScraper):
    def fetch_jobs(self) -> list[Job]:
        slug = self.config["slug"]
        url = BASE_URL.format(slug=slug)

        response = requests.get(url, timeout=15)
        response.raise_for_status()

        data = response.json()
        postings = data.get("jobs", [])

        jobs = []
        for posting in postings:
            description = posting.get("descriptionPlain", "") or ""
            if not description:
                html = posting.get("descriptionHtml", "")
                description = BeautifulSoup(html, "html.parser").get_text(" ") if html else ""

            jobs.append(
                Job(
                    id=f"ashby_{slug}_{posting['id']}",
                    company=self.company_name,
                    title=posting["title"],
                    location=posting.get("location", ""),
                    url=posting["jobUrl"],
                    department=posting.get("department") or posting.get("team"),
                    description=description,
                )
            )

        log.info(f"  [{self.company_name}] fetched {len(jobs)} jobs from Ashby")
        return jobs
