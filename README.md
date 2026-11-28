# Debren electricity alerts

## The problem

Residents of Debren (Дебрен), Bulgaria, need advance notice to plan around power cuts. ERM Zapad publishes dated PDFs covering many towns and villages. To find out whether their street may be affected tomorrow, a resident has to find the right document, look for Debren, and check again if the utility revises the hours. [ERM Zapad’s planned outage notices](https://info.ermzapad.bg/webint/vok/avplan.php?PLAN=FYI)

## How the notifier works

1. A Home Assistant automation starts the Python checker at **08:00 and 18:00 Bulgarian time**. It selects notices dated tomorrow and downloads their PDFs one at a time.
2. The checker reads the location and scheduled hours, matching **Дебрен** as a whole word so **Дебрене** is excluded. It reuses the parsed result when a PDF is unchanged.
3. It compares the resulting schedule with the last email sent to each recipient. The first match triggers a Bulgarian email with the affected area, hours, and utility link. A revised schedule triggers a correction. A missing or unreadable document leaves the previous alert in place.

For example, if the morning notice lists part of Debren from 09:00 to 12:00, recipients get one email. If the evening notice extends the work to 14:00, they get the revised hours. If nothing changes, there is no second email. These alerts cover planned work. A notice first published after the last check of the day can be missed.

## Installation on Home Assistant OS

1. Open **Settings → Apps → Install app → ⋮ → Repositories**.
2. Add `https://github.com/Adelin-Pachedzhiev/Electricity-cut-notifier`.
3. Select **Debren electricity alerts** and choose **Install**. Home Assistant builds the app on your device (amd64 or aarch64).

For a local installation, copy the repository’s `debren/` directory to `/addons/debren/`, reload the app store, and install from **Local apps**.

## How to use it

1. **Preview tomorrow’s schedule.** Leave **Preview** enabled, select **Start**, and open **Log**. No email credentials are needed. The app stops when the check finishes.
2. **Enable email.** In **Configuration**, enter your SMTP host, port, sender, a revocable password for a dedicated alerts mailbox, and your recipients. Disable **Preview**, save, and select **Start**. If tomorrow’s schedule has no Debren entry, a new recipient receives no email.
3. **Schedule the checks.** Set Home Assistant’s time zone to **Europe/Sofia**, then add the [morning and evening automation](debren/DOCS.md). It also checks when Home Assistant restarts from 08:00 onward.
4. **Retry a failed delivery.** Open **Log** to see what happened and select **Start** again before midnight. The app skips recipients who already received the current schedule.

Enter credentials locally. Home Assistant masks the password in the UI and makes it readable to the app at runtime. Keep backups encrypted. The app keeps downloaded PDFs temporarily and saves delivery history in `/data/state/` across restarts.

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
