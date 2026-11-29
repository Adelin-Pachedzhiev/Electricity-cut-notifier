from email.headerregistry import Address
from email.message import EmailMessage
from html import escape
import re
import smtplib
import ssl

from .scraper import SOURCE_URL

ADDRESS_CHECK_URL = "https://info.ermzapad.bg/webint/vok/avplan.php?BBKING=FYI"
URL_PATTERN = re.compile(r"https?://\S+")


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


def format_html_body(body):
    paragraphs = body.split("\n\n")
    opening = paragraphs[0].splitlines()
    title, date, *schedule = opening
    schedule_rows = "".join(
        f'<tr><td style="padding:8px 12px;border-bottom:1px solid #dce7e2;">'
        f'{escape(line)}</td></tr>'
        for line in schedule
    )
    sections = []
    for paragraph in paragraphs[1:]:
        lines = paragraph.splitlines()
        heading, *details = lines
        if heading == "Проверете дали вашият адрес е засегнат":
            match = URL_PATTERN.search("\n".join(details))
            if match:
                link = escape(match.group(), quote=True)
                sections.append(
                    '<div style="margin:20px 0;padding:18px;background:#edf5f0;'
                    'border-radius:8px;">'
                    f'<h2 style="margin:0 0 8px;font-size:17px;color:#173f35;">{escape(heading)}</h2>'
                    '<p style="margin:0 0 14px;">Въведете клиентския си номер, за да проверите адреса.</p>'
                    f'<a href="{link}" style="display:inline-block;padding:11px 16px;'
                    'background:#176b52;color:#ffffff;text-decoration:none;border-radius:5px;'
                    'font-weight:bold;">Проверка на адрес</a></div>'
                )
                continue
        if heading == "Повече информация":
            rendered = "<br>".join(_linkify(line) for line in details)
            sections.append(
                '<div style="margin-top:20px;padding-top:16px;border-top:1px solid #dce7e2;">'
                f'<h2 style="margin:0 0 8px;font-size:16px;color:#173f35;">{escape(heading)}</h2>'
                f'<p style="margin:0;line-height:1.6;color:#42534c;">{rendered}</p></div>'
            )
        else:
            rendered = "<br>".join(_linkify(line) for line in lines)
            sections.append(f'<p style="line-height:1.6;">{rendered}</p>')

    return (
        '<!doctype html><html><body style="margin:0;padding:24px;background:#f2f5f3;'
        'font-family:Arial,Helvetica,sans-serif;color:#24332d;">'
        '<table role="presentation" cellspacing="0" cellpadding="0" width="100%" '
        'style="max-width:620px;margin:0 auto;background:#ffffff;border-radius:10px;">'
        '<tr><td style="padding:26px 28px 20px;background:#173f35;color:#ffffff;'
        'border-radius:10px 10px 0 0;">'
        f'<div style="font-size:12px;letter-spacing:.5px;font-weight:bold;">{escape(title)}</div>'
        f'<div style="margin-top:9px;font-size:23px;font-weight:bold;">{escape(date)}</div>'
        '</td></tr><tr><td style="padding:20px 28px 8px;">'
        '<table role="presentation" cellspacing="0" cellpadding="0" width="100%" '
        'style="border:1px solid #dce7e2;border-radius:7px;border-spacing:0;">'
        f'{schedule_rows}</table>{"".join(sections)}</td></tr>'
        '<tr><td style="padding:0 28px 22px;font-size:12px;color:#65736c;">'
        'Известия за тока в Дебрен</td></tr></table></body></html>'
    )


def _linkify(text):
    rendered = []
    position = 0
    for match in URL_PATTERN.finditer(text):
        rendered.append(escape(text[position:match.start()]))
        url = match.group()
        rendered.append(
            f'<a href="{escape(url, quote=True)}" style="color:#176b52;">'
            f'{escape(url)}</a>'
        )
        position = match.end()
    rendered.append(escape(text[position:]))
    return "".join(rendered)


class EmailNotifier:
    def __init__(self, host, port, sender, password, sender_name="Electricity Cut Alert"):
        self.from_address = Address(display_name=sender_name, addr_spec=sender)
        self.host, self.port = host, port
        self.sender, self.password = sender, password

    def send(self, recipient, subject, body):
        message = EmailMessage()
        message["From"], message["To"], message["Subject"] = self.from_address, recipient, subject
        message.set_content(body)
        message.add_alternative(format_html_body(body), subtype="html")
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
