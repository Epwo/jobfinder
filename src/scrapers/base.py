from dataclasses import dataclass
from typing import Optional


@dataclass
class Job:
    id: str
    company: str
    title: str
    location: str
    url: str
    department: Optional[str] = None
    description: Optional[str] = None  # plain text, used for experience filtering


class BaseScraper:
    def __init__(self, company_config: dict):
        self.config = company_config
        self.company_name = company_config["name"]

    def fetch_jobs(self) -> list[Job]:
        raise NotImplementedError
