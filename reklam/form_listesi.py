"""Anında formu dolduran HERKESİ e-postayla gönderir (Mustafa istediğinde, elle çalıştırılır).
Depo ve iş kayıtları herkese açık: kişisel veri yalnızca e-postaya yazılır, kayda yalnızca sayı düşer."""
import datetime as dt, html, os, sys
sys.path.insert(0, os.path.dirname(__file__))
import izle, meta, mailer
from meta import get, get_all

ptok = get(izle.FORM_PAGE, fields="access_token").get("access_token")
eski, meta.TOKEN = meta.TOKEN, ptok
try:
    ls = get_all(f"{izle.FORM_ID}/leads", fields="created_time,field_data,ad_name")
finally:
    meta.TOKEN = eski
ls.sort(key=lambda l: l["created_time"])
satirlar, metin = [], []
for i, l in enumerate(ls, 1):
    f = {d["name"]: ", ".join(d.get("values", [])) for d in l.get("field_data", [])}
    t = dt.datetime.strptime(l["created_time"][:19], "%Y-%m-%dT%H:%M:%S").replace(tzinfo=dt.timezone.utc).astimezone(izle.TR)
    ad, tel, kurum = f.pop("full_name", ""), f.pop("phone_number", ""), f.pop("kurum_adi", "")
    diger = "; ".join(f"{k}: {v}" for k, v in f.items())
    zaman = f"{t:%d.%m.%Y %H:%M}"
    reklam = (l.get("ad_name") or "").replace(" | form", "")
    metin.append(f"{i}. {ad} | {tel} | {kurum} | {zaman} | {reklam} {diger}".strip())
    e = html.escape
    satirlar.append(f"<tr><td>{i}</td><td>{e(ad)}</td><td><a href='tel:{e(tel)}'>{e(tel)}</a></td><td>{e(kurum)}</td>"
                    f"<td>{zaman}</td><td>{e(reklam)}</td><td>{e(diger)}</td></tr>")
tablo = ("<table border='1' cellpadding='6' style='border-collapse:collapse;font-family:Arial;font-size:14px'>"
         "<tr style='background:#f3f4f6'><th>#</th><th>Ad soyad</th><th>Telefon</th><th>Anaokulu / kreş</th>"
         "<th>Tarih</th><th>Reklam</th><th>Diğer</th></tr>" + "".join(satirlar) + "</table>")
govde = (f"<p>Anında formu dolduran kişilerin tamamı ({len(ls)} kişi), eskiden yeniye:</p>{tablo}"
         "<p style='color:#666'>Telefona dokunarak doğrudan arayabilirsiniz.</p>")
mailer.send_html(f"KresApp: Formu dolduranlar ({len(ls)} kişi)", govde, "\n".join(metin) or "Henüz kimse yok.")
print("Form dolduran sayısı:", len(ls))
