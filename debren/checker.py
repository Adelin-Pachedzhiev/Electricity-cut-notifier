from pathlib import Path
from smtplib import SMTPException
from tempfile import TemporaryDirectory

from .email_notifier import format_schedule
from .pdf_parser import parse_pdf


def subject_for(day, current, previous):
    if current == previous or (previous is None and not current):
        return None
    title = "Планирано временно прекъсване на тока"
    if previous is not None:
        title = f"Актуализация: {title.lower()}"
    return f"{title} на {day:%d.%m.%Y}"


class Checker:
    def __init__(self, source, state, mailer):
        self.source = source
        self.state = state
        self.mailer = mailer

    def schedule_for(self, day, documents):
        slots = set()
        with TemporaryDirectory() as directory:
            path = Path(directory) / "schedule.pdf"
            for doc_id in documents:
                digest = self.source.download_pdf(doc_id, path)
                slots.update(self.state.parse_once(digest, lambda: parse_pdf(path, day)))
        return sorted(slots)

    def run(self, day, recipients):
        documents = self.source.documents_for(day)
        if not documents:
            print(f"No document listed for {day}.")
            return
        schedule = self.schedule_for(day, documents)
        body = format_schedule(day, schedule)
        print(body, flush=True)
        if self.mailer is None:
            return
        self.state.checked()
        failures = 0
        for recipient in dict.fromkeys(recipients):
            subject = subject_for(day, schedule, self.state.previous(recipient))
            if subject is None:
                continue
            try:
                self.mailer.send(recipient, subject, body)
            except (SMTPException, OSError) as error:
                print(f"Email delivery failed ({type(error).__name__}).")
                failures += 1
            else:
                self.state.delivered(recipient, schedule)
                print("Mail server accepted the alert.")
        if failures:
            raise RuntimeError(f"Email delivery failed for {failures} recipient(s)")
