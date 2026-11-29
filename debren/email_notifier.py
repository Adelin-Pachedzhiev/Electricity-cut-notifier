from email.headerregistry import Address
from email.message import EmailMessage
import smtplib
import ssl

from .scraper import SOURCE_URL

ADDRESS_CHECK_URL = "https://info.ermzapad.bg/webint/vok/avplan.php?BBKING=FYI"


def format_schedule(day, schedule):
    lines = [
        "ВЪЗМОЖНИ ВРЕМЕННИ СМУЩЕНИЯ НА ЕЛЕКТРОЗАХРАНВАНЕТО",
        f"ДЕБРЕН · УТРЕ, {day:%d.%m.%Y}",
    ]
    for slot in schedule:
        until = slot.end if slot.end_date == day.strftime("%d.%m.%Y") else f"{slot.end_date} {slot.end}"
        lines.append(f"Част от {slot.location}: {slot.start} – {until}")
    if not schedule:
        lines.append("В актуалния график няма посочено прекъсване за Дебрен.")
    lines.extend([
        "",
        "Проверете дали вашият адрес е засегнат",
        f"За проверката е необходим клиентски номер: {ADDRESS_CHECK_URL}",
        "",
        "Повече информация",
        "ЕРМ Запад съобщава за планирани дейности по електроразпределителната мрежа.",
        "Информацията е ориентировъчна. Това не означава прекъсване за цялото",
        "населено място или за всеки адрес, нито непременно за целия посочен период.",
        "",
        f"Източник: {SOURCE_URL}",
    ])
    return "\n".join(lines)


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
