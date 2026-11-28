# Debren electricity alerts

Get an email when [ERM Zapad’s published schedule](https://info.ermzapad.bg/webint/vok/avplan.php?PLAN=FYI) lists a planned power cut for **tomorrow in Debren (Дебрен), Bulgaria**. Each alert gives the affected location, the scheduled hours, and a link to the utility. The notices describe planned work; actual outages and emergency interruptions may differ.

## Install on Home Assistant OS

1. Open **Settings → Apps → Install app → ⋮ → Repositories** and add `https://github.com/Adelin-Pachedzhiev/Electricity-cut-notifier`.
2. Install **Debren electricity alerts**. Home Assistant builds it on your device (amd64 or aarch64).
3. Leave **Preview** on, select **Start**, and open **Log**. This checks tomorrow’s notices without email credentials. The app exits after each check, so seeing it stopped afterward is expected.
4. When ready to send, configure SMTP and the recipients, disable preview, and add the [twice-daily Home Assistant automation](debren/DOCS.md). Set Home Assistant’s time zone to **Europe/Sofia**.

For local installation, copy the `debren/` directory to `/addons/debren/`, reload the app store, and install from **Local apps**.

## When will I get an email?

| What happens | What the notifier does |
| --- | --- |
| The 08:00 check finds a cut for tomorrow | Sends the first alert to each recipient. |
| The 18:00 check finds a late notice or revised hours | Sends a first alert or the updated schedule. Recipients who already received the same schedule get no repeat. |
| A readable revision removes the last Debren entry | Sends an update to people who received the earlier alert. |
| A document is missing or unreadable | Reports the issue in the app log and preserves the last delivered schedule. |

The automation also checks after a Home Assistant restart from 08:00 onward. Notices first published after the last check of the day can be missed.

## Credentials and delivery history

Enter mail credentials locally in the app’s Configuration tab. Use a dedicated alerts mailbox and a revocable SMTP credential. Home Assistant masks the password in the UI and makes it readable to the app at runtime. Keep app backups encrypted.

Downloaded PDFs are temporary. The app stores parsed matches and each recipient’s last accepted email schedule in `/data/state/`, which survives app restarts. If SMTP delivery fails, check **Log** and select **Start** again before midnight. The retry skips recipients who already received the current schedule.

## Run from the command line

From the repository root on Linux or macOS with Python 3.9 or later:

```sh
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
python main.py --preview
```

For delivery, export `SENDER_EMAIL`, `SENDER_PASSWORD`, and comma-separated `EMAIL_RECIPIENTS`, then run `python main.py`. Set the SMTP host and port in [settings.json](debren/settings.json). The CLI saves history to `./state/` unless you set `STATE_DIR`.

Run the offline test suite with `python -m unittest discover -s tests`. It uses saved notices and a recording mail sender. GitHub Actions also provides a manually triggered preview for checking the live source.
