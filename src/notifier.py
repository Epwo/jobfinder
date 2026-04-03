import logging
import os
from collections import defaultdict
from datetime import date

import requests

from .scrapers.base import Job

log = logging.getLogger(__name__)

# Discord embed colour (blurple-ish blue)
EMBED_COLOR = 0x5865F2
# Discord limits: 25 fields per embed, 1024 chars per field value
MAX_FIELDS = 25
MAX_FIELD_VALUE = 1024


def send_discord_digest(new_jobs: list[Job]):
    webhook_url = os.getenv("DISCORD_WEBHOOK_URL")
    if not webhook_url:
        raise ValueError("DISCORD_WEBHOOK_URL is not set in your .env file.")

    today = date.today().strftime("%d %b %Y")
    n = len(new_jobs)
    embeds = _build_embeds(new_jobs, today)

    # Discord allows up to 10 embeds per message; split if needed
    for chunk in _chunks(embeds, 10):
        payload = {"embeds": chunk}
        # Only add the top-level content on the first message
        if chunk is embeds[:len(chunk)]:
            payload["content"] = f"**JobFinder** · {n} new job{'s' if n > 1 else ''} · {today}"

        resp = requests.post(webhook_url, json=payload, timeout=10)
        resp.raise_for_status()

    log.info("Discord digest sent (%d job%s)", n, "s" if n > 1 else "")


def _build_embeds(jobs: list[Job], today: str) -> list[dict]:
    by_company: dict[str, list[Job]] = defaultdict(list)
    for job in jobs:
        by_company[job.company].append(job)

    fields = []
    for company, company_jobs in sorted(by_company.items()):
        lines = []
        for j in company_jobs:
            dept = f" · {j.department}" if j.department else ""
            loc = f" `{j.location}`" if j.location else ""
            line = f"[{j.title}]({j.url}){dept}{loc}"
            lines.append(line)

        # Truncate field value if it exceeds Discord's limit
        value = "\n".join(f"• {l}" for l in lines)
        if len(value) > MAX_FIELD_VALUE:
            value = value[: MAX_FIELD_VALUE - 3] + "..."

        fields.append({"name": company, "value": value, "inline": False})

    # Split into embeds of MAX_FIELDS fields each
    embeds = []
    for i, field_chunk in enumerate(_chunks(fields, MAX_FIELDS)):
        embed = {
            "color": EMBED_COLOR,
            "fields": field_chunk,
        }
        if i == 0:
            embed["title"] = "New job postings"
            embed["footer"] = {"text": "JobFinder"}
        embeds.append(embed)

    return embeds


def _chunks(lst: list, n: int):
    for i in range(0, len(lst), n):
        yield lst[i : i + n]
