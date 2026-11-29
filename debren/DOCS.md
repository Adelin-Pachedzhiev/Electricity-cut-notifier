# Debren electricity alerts

1. In the app's Configuration tab leave **Preview** enabled, save and select **Start**. Open **Log** to see the result for tomorrow in Debren. The app stops after each check. Preview needs no mail credentials.
2. Enter the SMTP server and port (587 for STARTTLS or 465 for implicit TLS), sender address, a dedicated alerts mailbox's revocable SMTP password, and a test recipient. Set **sender_name** to the name residents should see, such as **Electricity Cut Alert** or **Известия за тока в Дебрен**. The sender address is visible in message details and receives replies. Enter the password in the masked app option or reference a Home Assistant secret. Supervisor makes the resolved credential available in the app's private options file. Keep backups encrypted.
3. Disable Preview, save, and start the app manually. A message is sent only when the utility has published a matching schedule. Start again to confirm the same schedule produces no repeat email. Then configure the intended recipients.
4. Set the Home Assistant time zone to **Europe/Sofia** and create the automation below in **Settings → Automations & scenes → Create automation → Edit in YAML**. Replace the placeholder with the installed app's full slug, shown in the app page URL, or choose the app in the action editor.

```yaml
alias: Check tomorrow's power cuts in Debren
triggers:
  - trigger: time
    at: ["08:00:00", "18:00:00"]
  - trigger: homeassistant
    event: start
conditions:
  - condition: template
    value_template: "{{ now().hour >= 8 }}"
actions:
  - action: hassio.app_start
    data:
      app: REPLACE_WITH_INSTALLED_APP_SLUG
mode: single
```

Each check uses tomorrow's Bulgarian calendar date. A startup after 08:00 also checks tomorrow, including after the evening run. A notice appearing after the last check of the day can be missed. Review the app log after a failure and use **Start** again before midnight to retry.

The app downloads one PDF at a time to temporary storage and caches parsed results by content hash. Daily JSON files in the app's private `/data/state/` record successful SMTP delivery per recipient. Include the app in Home Assistant backups. The date filenames and delivery format match the previous CLI's `state/` directory. Restoring an older backup can repeat an alert sent after that backup. A crash between SMTP acceptance and the state write can also cause a duplicate.
