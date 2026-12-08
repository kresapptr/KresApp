"""E-posta (yalnızca mxsoysal@gmail.com).

Mustafa (8 Aralık): "herşey için zırt pırt mail atma". `send()` artık acil olmayan her
haberi e-posta yerine olay günlüğüne yazar (olay.py); hepsi 09:00 sabah raporunda toplanır.
Acil olanlar (konu "HATA" içeriyorsa ya da acil=True) hemen e-postayla gider.
"""
import os, smtplib, sys
from email.message import EmailMessage

sys.path.insert(0, os.path.dirname(__file__))
TO = "mxsoysal@gmail.com"


def _gonder(subject, text, html=None):
    pw = os.environ.get("GMAIL_APP_PASSWORD")
    if not pw:
        print("GMAIL_APP_PASSWORD yok, e-posta atlanıyor.\n" + subject + "\n" + text)
        return
    msg = EmailMessage()
    msg["From"] = f"KresApp <{TO}>"
    msg["To"] = TO
    msg["Subject"] = subject
    msg.set_content(text)
    if html:
        msg.add_alternative(html, subtype="html")
    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as s:
        s.login(TO, pw.replace(" ", ""))
        s.send_message(msg)
    print("E-posta gönderildi:", subject)


def send_html(subject, html, text):
    _gonder(subject, text, html)


def send(subject, body, acil=None, kategori="reklam"):
    if acil is None:
        acil = "HATA" in subject.upper()
    baslik = subject.replace("KresApp reklam: ", "").replace("KresApp: ", "")
    if not acil:
        import olay
        if olay.kaydet(kategori, baslik, body):
            return
    import rapor_html
    _gonder(subject, body, rapor_html.acil(baslik, body))
