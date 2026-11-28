import fcntl
import json
from contextlib import contextmanager
from dataclasses import astuple
from datetime import datetime, timezone

from .pdf_parser import CITY, CITY_PATTERN, Outage


def encode(schedule):
    return [list(astuple(slot)) for slot in schedule]


class DailyState:
    def __init__(self, path):
        self.path = path
        self.data = json.loads(path.read_text()) if path.exists() else {"parsed": {}, "sent": {}}

    def parse_once(self, digest, parse):
        key = json.dumps([digest, [CITY]])
        cache = self.data["parsed"]
        if key not in cache:
            cache[key] = encode(parse())
        return [Outage(*row) for row in cache[key]]

    def previous(self, recipient):
        rows = self.data["sent"].get(recipient)
        if rows is None:
            return None
        # Earlier versions also monitored Garmen. Only compare Debren deliveries.
        relevant = [Outage(*row) for row in rows if CITY_PATTERN.search(row[0])]
        if rows and not relevant:
            return None
        return relevant

    def checked(self):
        self.data["last_checked"] = datetime.now(timezone.utc).isoformat()
        self.save()

    def delivered(self, recipient, schedule):
        self.data["sent"][recipient] = encode(schedule)
        self.save()

    def save(self):
        temp = self.path.with_suffix(".tmp")
        temp.write_text(json.dumps(self.data, ensure_ascii=False), encoding="utf-8")
        temp.replace(self.path)


@contextmanager
def open_state(directory, target):
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    with (directory / "checker.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield DailyState(directory / f"{target.isoformat()}.json")
