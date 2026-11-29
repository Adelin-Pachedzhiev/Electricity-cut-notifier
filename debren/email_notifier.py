from email.headerregistry import Address
from email.message import EmailMessage
import smtplib
import ssl

from .scraper import SOURCE_URL


def format_schedule(day, schedule):
    lines = [f"Планирани прекъсвания на тока за утре ({day:%d.%m.%Y}) в Дебрен", ""]
    for slot in schedule:
        until = slot.end if slot.end_date == day.strftime("%d.%m.%Y") else f"{slot.end_date} {slot.end}"
        lines.append(f"Част от {slot.location}: {slot.start} – {until}")
    if not schedule:
        lines.append("В актуалния график няма посочено прекъсване за Дебрен.")
    return "\n".join([*lines, "", f"Източник: {SOURCE_URL}"])


class EmailNotifier:
    def __init__(self, host, port, sender, password, sender_name="Electricity Cut Alert"):
        self.from_address = Address(display_name=sender_name, addr_spec=sender)
        self.host, self.port = host, port
        self.sender, self.password = sender, password

    def send(self, recipient, subject, body):
        message = EmailMessage()
        message["From"], message["To"], message["Subject"] = self.from_address, recipient, subject
        message.set_content(body)
        context = ssl.create_default_context()
        if self.port == 465:
            connection = smtplib.SMTP_SSL(self.host, self.port, timeout=30, context=context)
        else:
            connection = smtplib.SMTP(self.host, self.port, timeout=30)
        with connection:
            if self.port != 465:
                connection.starttls(context=context)
            connection.login(self.sender, self.password)
            connection.send_message(message, from_addr=self.sender)
