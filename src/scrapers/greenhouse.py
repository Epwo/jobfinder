import logging

import requests
from bs4 import BeautifulSoup

from .base import BaseScraper, Job

log = logging.getLogger(__name__)

BASE_URL = "https://boards-api.greenhouse.io/v1/boards/{slug}/jobs?content=true"


class GreenhouseScraper(BaseScraper):
    def fetch_jobs(self) -> list[Job]:
        slug = self.config["slug"]
        url = BASE_URL.format(slug=slug)

        response = requests.get(url, timeout=15)
        response.raise_for_status()

        jobs = []
        for job in response.json().get("jobs", []):
            location = job.get("location", {}).get("name", "")
            department = None
            if job.get("departments"):
                department = job["departments"][0].get("name")

            html = job.get("content", "")
            description = BeautifulSoup(html, "html.parser").get_text(" ") if html else ""

            jobs.append(
                Job(
                    id=f"greenhouse_{slug}_{job['id']}",
                    company=self.company_name,
                    title=job["title"],
                    location=location,
                    url=job["absolute_url"],
                    department=department,
                    description=description,
                )
            )

        log.info(f"  [{self.company_name}] fetched {len(jobs)} jobs from Greenhouse")
        return jobs
