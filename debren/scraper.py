import hashlib
import re

from bs4 import BeautifulSoup

ENDPOINT = "https://info.ermzapad.bg/webint/vok/avplan.php"
SOURCE_URL = ENDPOINT + "?PLAN=FYI"
TIMEOUT = (5, 30)


class ElectricityCutScraper:
    def __init__(self, session):
        self.session = session

    def documents_for(self, target):
        with self.session.post(ENDPOINT, data={"action": "showpdf"}, timeout=TIMEOUT) as response:
            response.raise_for_status()
            soup = BeautifulSoup(response.content, "html.parser")
        items = soup.select("li.list-group-item")
        if not items:
            raise ValueError("Unrecognized document index")
        ids = set()
        for item in items:
            badge = item.select_one("span.badge")
            link = item.select_one("a[href]")
            if badge is None or link is None:
                raise ValueError("Incomplete entry in the document index")
            if badge.get_text(strip=True) == target.strftime("%d.%m.%Y"):
                match = re.search(r"previewdoc\((\d+)\)", link["href"])
                if not match:
                    raise ValueError("Unrecognized document link")
                ids.add(match[1])
        return sorted(ids)

    def download_pdf(self, doc_id, path):
        data = {"action": "showdocid", "doc_id": doc_id}
        digest = hashlib.sha256()
        with self.session.post(ENDPOINT, data=data, stream=True, timeout=TIMEOUT) as response:
            response.raise_for_status()
            with path.open("wb") as output:
                for chunk in response.iter_content(65536):
                    if output.tell() + len(chunk) > 20 * 1024 * 1024:
                        raise ValueError("PDF exceeds 20 MiB")
                    output.write(chunk)
                    digest.update(chunk)
        with path.open("rb") as downloaded:
            if downloaded.read(5) != b"%PDF-":
                raise ValueError("Expected a PDF")
        return digest.hexdigest()
