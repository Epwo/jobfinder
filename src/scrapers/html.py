import logging

import requests
from bs4 import BeautifulSoup

from .base import BaseScraper, Job

log = logging.getLogger(__name__)


class HTMLScraper(BaseScraper):
    """
    Generic scraper for companies with custom career pages.
    Configure via config.yaml with CSS selectors:
      url, job_selector, title_selector, link_selector, location_selector (optional)
    """

    def fetch_jobs(self) -> list[Job]:
        url = self.config["url"]
        job_sel = self.config["job_selector"]
        title_sel = self.config["title_selector"]
        link_sel = self.config["link_selector"]
        location_sel = self.config.get("location_selector")

        headers = {"User-Agent": "Mozilla/5.0 (compatible; JobFinder/1.0)"}
        response = requests.get(url, headers=headers, timeout=15)
        response.raise_for_status()

        soup = BeautifulSoup(response.text, "html.parser")
        job_elements = soup.select(job_sel)

        jobs = []
        for i, el in enumerate(job_elements):
            title_el = el.select_one(title_sel)
            link_el = el.select_one(link_sel)

            if not title_el or not link_el:
                continue

            title = title_el.get_text(strip=True)
            href = link_el.get("href", "")
            if href.startswith("/"):
                from urllib.parse import urlparse
                parsed = urlparse(url)
                href = f"{parsed.scheme}://{parsed.netloc}{href}"

            location = ""
            if location_sel:
                loc_el = el.select_one(location_sel)
                if loc_el:
                    location = loc_el.get_text(strip=True)

            slug = self.config.get("slug", self.company_name.lower().replace(" ", "_"))
            jobs.append(
                Job(
                    id=f"html_{slug}_{i}_{title[:40].replace(' ', '_')}",
                    company=self.company_name,
                    title=title,
                    location=location,
                    url=href,
                )
            )

        log.info(f"  [{self.company_name}] fetched {len(jobs)} jobs via HTML scraping")
        return jobs
