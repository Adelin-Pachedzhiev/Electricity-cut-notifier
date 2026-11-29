"""Check tomorrow's planned electricity cuts in Debren."""
import argparse
from datetime import datetime, timedelta
import json
import os
from pathlib import Path
import signal
from zoneinfo import ZoneInfo

import requests

from .checker import Checker
from .email_notifier import EmailNotifier
from .scraper import ElectricityCutScraper
from .state import open_state


def tomorrow(now):
    return now.astimezone(ZoneInfo("Europe/Sofia")).date() + timedelta(days=1)


def local_options():
    settings = json.loads(Path(__file__).with_name("settings.json").read_text())
    return dict(settings, sender=os.getenv("SENDER_EMAIL"), smtp_password=os.getenv("SENDER_PASSWORD"),
                recipients=os.getenv("EMAIL_RECIPIENTS", "").split(","))


def delivery(options, preview):
    if preview:
        return None, []
    recipients = [r.strip() for r in options.get("recipients", []) if r.strip()]
    if not recipients or not options.get("smtp_password") or not options.get("sender"):
        raise ValueError("Configure the sender, SMTP password and recipients before disabling preview.")
    return EmailNotifier(options["smtp_server"], options["smtp_port"],
                         options["sender"], options["smtp_password"],
                         options.get("sender_name", "Electricity Cut Alert")), recipients


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preview", action="store_true", help="Show tomorrow's schedule without sending mail")
    parser.add_argument("--options", type=Path, help="Home Assistant app options file")
    args = parser.parse_args()
    signal.alarm(300)
    options = json.loads(args.options.read_text()) if args.options else local_options()
    preview = args.preview or options.get("preview", bool(args.options))
    mailer, recipients = delivery(options, preview)
    target = tomorrow(datetime.now().astimezone())
    directory = Path(os.getenv("STATE_DIR", "/data/state" if args.options else "state"))
    with open_state(directory, target) as state, requests.Session() as session:
        Checker(ElectricityCutScraper(session), state, mailer).run(target, recipients)


if __name__ == "__main__":
    main()
