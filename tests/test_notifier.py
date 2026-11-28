import hashlib
import json
from datetime import date, datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

from debren.checker import Checker
from debren.main import delivery, tomorrow
from debren.pdf_parser import parse_pages, parse_pdf
from debren.scraper import ElectricityCutScraper
from debren.state import open_state

DAY = date(2026, 12, 1)
FIXTURES = Path(__file__).with_name("fixtures")
ROW = "Част от ДЕБРЕН 01.12.2026 09:00 01.12.2026 12:00"


class FixtureSource:
    def __init__(self):
        self.ids = ["123"]
        self.content = (FIXTURES / "notice.pdf").read_bytes()

    def documents_for(self, day):
        return self.ids

    def download_pdf(self, doc_id, path):
        path.write_bytes(self.content)
        return hashlib.sha256(self.content).hexdigest()


class NotifierTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.directory = Path(temp.name)
        self.source = FixtureSource()
        self.mail = Mock()
        self.path = self.directory / f"{DAY}.json"

    def check(self, preview=False):
        with open_state(self.directory, DAY) as state:
            Checker(self.source, state, None if preview else self.mail).run(DAY, ["a", "b"])

    def test_first_notice_then_restart(self):
        self.check()
        self.assertEqual(self.mail.send.call_count, 2)
        self.assertIn("09:00 – 12:00", self.mail.send.call_args.args[2])
        self.assertNotIn("ДЕБРЕНЕ", self.mail.send.call_args.args[2])
        with patch("debren.checker.parse_pdf", side_effect=AssertionError("cache missed")):
            self.check()
        self.assertEqual(self.mail.send.call_count, 2)

    def test_partial_delivery(self):
        self.mail.send.side_effect = [None, OSError(), None]
        with self.assertRaises(RuntimeError):
            self.check()
        self.check()
        self.assertEqual([call.args[0] for call in self.mail.send.call_args_list], ["a", "b", "b"])

    def test_revisions(self):
        self.check()
        for revised in (ROW.replace("09:00", "10:00"), ROW.replace("ДЕБРЕН", "ДЕБРЕНЕ")):
            self.source.content = revised.encode()
            with patch("debren.checker.parse_pdf", return_value=parse_pages([revised], DAY)):
                self.check()
                self.check()
            self.assertIn("Актуализация", self.mail.send.call_args.args[1])
        self.assertEqual(self.mail.send.call_count, 6)
        self.assertIn("няма посочено", self.mail.send.call_args.args[2])

    def test_missing_and_invalid_preserve_history(self):
        self.check()
        before = self.path.read_bytes()
        self.source.ids = []
        self.check()
        self.source.ids = ["123"]
        self.source.content = b"invalid"
        from PyPDF2.errors import PdfReadError
        with self.assertRaises(PdfReadError):
            self.check()
        self.assertEqual(before, self.path.read_bytes())
        self.assertEqual(self.mail.send.call_count, 2)

    def test_preview_and_legacy_state(self):
        self.assertEqual(delivery({}, True), (None, []))
        slot = ["ДЕБРЕН", "09:00", "01.12.2026", "12:00"]
        self.path.write_text(json.dumps({"parsed": {}, "sent": {"a": [slot]}}))
        before = self.path.read_bytes()
        self.check(preview=True)
        self.assertEqual(before, self.path.read_bytes())
        self.mail.send.assert_not_called()
        self.check()
        self.assertEqual(self.mail.send.call_count, 1)
        self.assertEqual(self.mail.send.call_args.args[0], "b")

    def test_app_entry_preview(self):
        options = self.directory / "options.json"
        options.write_text('{"preview": true}')
        with patch("sys.argv", ["main", "--options", str(options)]), \
                patch("debren.main.signal.alarm"), \
                patch.dict("os.environ", {"STATE_DIR": str(self.directory)}), \
                patch("debren.main.tomorrow", return_value=DAY), \
                patch("debren.main.ElectricityCutScraper", return_value=self.source):
            from debren.main import main
            main()
        self.assertFalse(self.path.exists())

    def test_old_garmen_only_delivery(self):
        slot = ["ГЪРМЕН", "09:00", "01.12.2026", "12:00"]
        self.path.write_text(json.dumps({"parsed": {}, "sent": {"a": [slot]}}))
        revised = ROW.replace("ДЕБРЕН", "ДЕБРЕНЕ")
        with patch("debren.checker.parse_pdf", return_value=parse_pages([revised], DAY)):
            self.check()
        self.mail.send.assert_not_called()

    def test_date_and_pdf(self):
        self.assertEqual(tomorrow(datetime(2026, 11, 29, 22, tzinfo=timezone.utc)), DAY)
        self.assertEqual(len(parse_pdf(FIXTURES / "notice.pdf", DAY)), 1)
        with self.assertRaises(ValueError):
            parse_pages([ROW + "\nЧаст от ДЕБРЕН 10:00"], DAY)

    def test_source_index(self):
        from unittest.mock import MagicMock
        session = MagicMock()
        session.post.return_value.__enter__.return_value.content = (FIXTURES / "index.html").read_bytes()
        source = ElectricityCutScraper(session)
        self.assertEqual(source.documents_for(DAY), ["123"])
        self.assertEqual(source.documents_for(date(2026, 12, 2)), [])
