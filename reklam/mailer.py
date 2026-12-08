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


def acil(baslik, ne_oldu, adimlar=(), etki="", kayit_url="", tur="acil", deneme=False):
    """Ayrı e-posta için ortak şablon (Mustafa, 8 Aralık: acil mailler de okunabilir olsun).
    baslik: ne oldu, kısa. ne_oldu: tek cümle, teknik terim yok.
    adimlar: Mustafa'nın yapacakları; metin ya da (metin, bağlantı, düğme yazısı).
    tur: "acil" (kırmızı) ya da "adim" (turuncu, hatırlatma/onay).
    Teknik hata metni gövdeye yazılmaz; gerekiyorsa kayit_url ile iş kaydına bağlantı verilir."""
    import datetime as dt, rapor_html
    simdi = dt.datetime.utcnow() + dt.timedelta(hours=3)
    aylar = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]
    tarih = f"{simdi.day} {aylar[simdi.month - 1]} {simdi:%H:%M}"
    konu = ("Acil: " if tur == "acil" else "Sizden bir adım gerekiyor: ") + baslik
    if deneme:
        konu = "[Deneme] " + konu
    _gonder(konu, rapor_html.acil_metin(baslik, ne_oldu, adimlar, etki, kayit_url),
            rapor_html.acil(baslik, ne_oldu, adimlar, etki, kayit_url, tur, tarih))


def send(subject, body, acil=None, kategori="reklam"):
    """Eski arayüz. Acil değilse sabah raporuna olay olarak yazar; acilse ham metni göstermeden
    ortak acil şablonla gönderir (ayrıntı yalnızca düz metin kısmında kalır)."""
    if acil is None:
        acil = any(k in subject.upper() for k in ("HATA", "ACİL", "ACIL"))
    baslik = subject.replace("KresApp reklam: ", "").replace("KresApp: ", "").replace("ACİL | ", "")
    if not acil:
        import olay
        if olay.kaydet(kategori, baslik, body):
            return
        _gonder(subject, body)
        return
    import rapor_html
    adim = ["Bu e-postayı KresApp proje sohbetine iletin ya da “düzelt” yazın; sorunu inceleyip düzeltelim."]
    _gonder("Acil: " + baslik,
            rapor_html.acil_metin(baslik, "Otomatik bir işlem tamamlanamadı.", adim) + "\n\nAyrıntı:\n" + body,
            rapor_html.acil(baslik, "Otomatik bir işlem tamamlanamadı. Reklam ayarları bu adımda değişmemiş olabilir.", adim, tarih=""))
