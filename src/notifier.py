import logging
import os
import smtplib
from collections import defaultdict
from datetime import date
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from .scrapers.base import Job

log = logging.getLogger(__name__)


def send_email_digest(new_jobs: list[Job]):
    smtp_host = os.getenv("SMTP_HOST", "smtp.gmail.com")
    smtp_port = int(os.getenv("SMTP_PORT", "587"))
    smtp_user = os.getenv("SMTP_USER")
    smtp_password = os.getenv("SMTP_PASSWORD")
    email_to = os.getenv("EMAIL_TO")

    if not all([smtp_user, smtp_password, email_to]):
        raise ValueError(
            "Missing email config. Set SMTP_USER, SMTP_PASSWORD, EMAIL_TO in your .env file."
        )

    subject = f"JobFinder — {len(new_jobs)} new job{'s' if len(new_jobs) > 1 else ''} • {date.today():%d %b %Y}"

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = smtp_user
    msg["To"] = email_to
    msg.attach(MIMEText(_build_html(new_jobs), "html"))
    msg.attach(MIMEText(_build_text(new_jobs), "plain"))

    with smtplib.SMTP(smtp_host, smtp_port) as server:
        server.starttls()
        server.login(smtp_user, smtp_password)
        server.sendmail(smtp_user, email_to, msg.as_string())

    log.info("Email digest sent to %s", email_to)


def _build_html(jobs: list[Job]) -> str:
    by_company: dict[str, list[Job]] = defaultdict(list)
    for job in jobs:
        by_company[job.company].append(job)

    sections = []
    for company, company_jobs in sorted(by_company.items()):
        rows = ""
        for j in company_jobs:
            dept = f"<span style='color:#6b7280'> · {j.department}</span>" if j.department else ""
            loc = f"<span style='color:#9ca3af; font-size:13px'> — {j.location}</span>" if j.location else ""
            rows += f"""
            <tr>
              <td style='padding:8px 0; border-bottom:1px solid #f3f4f6'>
                <a href='{j.url}' style='color:#2563eb; font-weight:500; text-decoration:none'>{j.title}</a>
                {dept}{loc}
              </td>
            </tr>"""

        sections.append(f"""
        <h2 style='font-size:16px; color:#111827; margin:24px 0 8px'>{company}</h2>
        <table style='width:100%; border-collapse:collapse'>{rows}</table>""")

    body = "\n".join(sections)
    today = date.today().strftime("%d %b %Y")
    return f"""
    <html>
    <body style='font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;
                 max-width:620px; margin:auto; padding:24px; color:#374151'>
      <h1 style='font-size:22px; margin-bottom:4px'>New job postings</h1>
      <p style='color:#6b7280; margin-top:0'>{today} · {len(jobs)} new listing{'s' if len(jobs) > 1 else ''}</p>
      {body}
      <p style='color:#d1d5db; font-size:12px; margin-top:40px'>Sent by JobFinder</p>
    </body>
    </html>"""


def _build_text(jobs: list[Job]) -> str:
    by_company: dict[str, list[Job]] = defaultdict(list)
    for job in jobs:
        by_company[job.company].append(job)

    lines = [f"New job postings — {date.today():%d %b %Y}", "=" * 40, ""]
    for company, company_jobs in sorted(by_company.items()):
        lines.append(f"## {company}")
        for j in company_jobs:
            dept = f" [{j.department}]" if j.department else ""
            lines.append(f"  • {j.title}{dept} ({j.location})")
            lines.append(f"    {j.url}")
        lines.append("")
    return "\n".join(lines)
