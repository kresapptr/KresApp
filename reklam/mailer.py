import os, smtplib
from email.message import EmailMessage

TO = "mxsoysal@gmail.com"


def send(subject, body):
    pw = os.environ.get("GMAIL_APP_PASSWORD")
    if not pw:
        print("GMAIL_APP_PASSWORD yok, e-posta atlanıyor.\n" + subject + "\n" + body)
        return
    msg = EmailMessage()
    msg["From"] = f"KresApp Reklam <{TO}>"
    msg["To"] = TO
    msg["Subject"] = subject
    msg.set_content(body)
    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as s:
        s.login(TO, pw.replace(" ", ""))
        s.send_message(msg)
    print("E-posta gönderildi:", subject)
