from dataclasses import dataclass
import re

from PyPDF2 import PdfReader

CITY = "ДЕБРЕН"
CITY_PATTERN = re.compile(r"\bДЕБРЕН\b", re.I)
ROW = re.compile(
    r"Част от\s+(.+?)\s+(\d{2}\.\d{2}\.\d{4})\s+(\d{2}:\d{2})\s+"
    r"(\d{2}\.\d{2}\.\d{4})\s+(\d{2}:\d{2})", re.I
)


@dataclass(frozen=True, order=True)
class Outage:
    location: str
    start: str
    end_date: str
    end: str


def parse_pages(pages, target):
    day = target.strftime("%d.%m.%Y")
    found_day = False
    outages = set()
    for page in pages:
        if not page or not page.strip():
            raise ValueError("PDF contains an unreadable page")
        for line in page.splitlines():
            # A line can contain more than one locality after PDF text extraction.
            for part in re.split(r"(?=Част от\s)", line, flags=re.I):
                if not part.lower().startswith("част от"):
                    continue
                match = ROW.match(part)
                if not match:
                    if CITY_PATTERN.search(part) or re.search(r"\d{2}:\d{2}", part):
                        raise ValueError("Incomplete outage row")
                    continue
                location, date, start, end_date, end = match.groups()
                if date == day:
                    found_day = True
                    if CITY_PATTERN.search(location):
                        outages.add(Outage(" ".join(location.split()), start, end_date, end))
    if not found_day:
        raise ValueError(f"Could not recognize a schedule for {day}")
    return sorted(outages)


def parse_pdf(path, target):
    with path.open("rb") as stream:
        reader = PdfReader(stream)
        return parse_pages((page.extract_text() for page in reader.pages), target)
