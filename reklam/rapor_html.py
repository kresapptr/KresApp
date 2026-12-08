"""Sabah raporu ve acil uyarı e-postalarının HTML şablonu.

Gmail uyumu için: yalnızca tablo düzeni ve satır içi stil (flex/grid/harici CSS yok),
tek sütun, en fazla 600 px; telefonda kartlar 2x2 kalır.
"""
from html import escape

LOGO = "https://raw.githubusercontent.com/kresapptr/KresApp/main/reklam/logo.png"
FONT = "'Plus Jakarta Sans',-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Helvetica,Arial,sans-serif"
INK, MUTED, FAINT, LINE = "#1a1714", "#6b645c", "#9a9288", "#ece6db"
BG, CARD, CREAM = "#f4f0e8", "#ffffff", "#fdf8f0"
BLUE, ORANGE = "#1869F2", "#FF7A00"

ROZET = {
    "yayinda": ("Yayında", "#0f7b4f", "#e6f5ee"),
    "duraklatildi": ("Duraklatıldı", "#8a5a00", "#fdf1dc"),
    "inceleniyor": ("İnceleniyor", BLUE, "#e8f0fe"),
    "reddedildi": ("Reddedildi", "#b42318", "#fdecea"),
    "bitti": ("Bitti", MUTED, "#f1ede6"),
}


def tl(x):
    return "₺" + f"{x:,.0f}".replace(",", ".")


def sayi(x):
    return f"{x:,.0f}".replace(",", ".")


def e(s):
    return escape(str(s))


def rozet(kod):
    ad, fg, bg = ROZET.get(kod, (kod, MUTED, "#f1ede6"))
    return (f'<span style="display:inline-block;padding:3px 9px;border-radius:999px;background:{bg};'
            f'color:{fg};font-size:12px;font-weight:600;line-height:16px;white-space:nowrap">{e(ad)}</span>')


def _sayfa(onbaslik, govde, tarih=""):
    return f"""<!doctype html>
<html lang="tr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="color-scheme" content="light"><title>KresApp</title>
<link href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;600;700;800&display=swap" rel="stylesheet">
</head>
<body style="margin:0;padding:0;background:{BG};-webkit-text-size-adjust:100%">
<div style="display:none;max-height:0;overflow:hidden;opacity:0;color:{BG}">{e(onbaslik)}</div>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:{BG}">
<tr><td align="center" style="padding:28px 12px">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:600px;font-family:{FONT};color:{INK}">
<tr><td style="padding:0 8px 18px">
  <table role="presentation" width="100%" cellpadding="0" cellspacing="0"><tr>
    <td style="vertical-align:middle"><img src="{LOGO}" width="30" height="30" alt="" style="display:inline-block;vertical-align:middle;border:0">
      <span style="display:inline-block;vertical-align:middle;margin-left:8px;font-size:17px;font-weight:800;letter-spacing:-0.2px;color:{INK}">KresApp</span></td>
    <td align="right" style="vertical-align:middle;font-size:13px;color:{MUTED}">{e(tarih)}</td>
  </tr></table>
</td></tr>
<tr><td style="background:{CARD};border-radius:16px;border:1px solid {LINE};padding:32px 28px">
{govde}
</td></tr>
<tr><td style="padding:20px 8px 0;font-size:12px;line-height:18px;color:{FAINT};text-align:center">
Bu e-posta KresApp reklam otomasyonu tarafından her sabah 09:00'da gönderilir.<br>
Acil bir durum olmadıkça gün içinde ayrı e-posta gelmez.
</td></tr>
</table></td></tr></table></body></html>"""


def _baslik(ust, ana):
    return (f'<div style="font-size:12px;font-weight:700;letter-spacing:0.8px;text-transform:uppercase;color:{ORANGE}">{e(ust)}</div>'
            f'<h1 style="margin:6px 0 0;font-size:26px;line-height:32px;font-weight:800;letter-spacing:-0.5px;color:{INK}">{e(ana)}</h1>')


def _bolum(baslik, icerik, alt=""):
    alt_html = f'<div style="margin-top:2px;font-size:13px;color:{MUTED}">{e(alt)}</div>' if alt else ""
    return (f'<div style="margin-top:36px;padding-top:28px;border-top:1px solid {LINE}">'
            f'<h2 style="margin:0;font-size:17px;line-height:24px;font-weight:700;letter-spacing:-0.2px;color:{INK}">{e(baslik)}</h2>'
            f'{alt_html}<div style="margin-top:14px">{icerik}</div></div>')


def _bos(metin):
    return f'<div style="font-size:14px;color:{MUTED};padding:12px 14px;background:{CREAM};border-radius:10px">{e(metin)}</div>'


def _kartlar(kpi):
    hucre = []
    for k in kpi:
        bar = ""
        if k.get("ilerleme") is not None:
            p = max(0, min(100, round(k["ilerleme"])))
            bar = (f'<div style="margin-top:10px;height:5px;background:{LINE};border-radius:3px">'
                   f'<div style="width:{p}%;height:5px;background:{BLUE};border-radius:3px"></div></div>')
        hucre.append(
            f'<td width="50%" style="padding:5px;vertical-align:top">'
            f'<div style="background:{CREAM};border-radius:12px;padding:16px 16px 15px">'
            f'<div style="font-size:12px;font-weight:600;color:{MUTED}">{e(k["etiket"])}</div>'
            f'<div style="margin-top:6px;font-size:28px;line-height:32px;font-weight:800;letter-spacing:-0.8px;color:{INK}">{e(k["deger"])}</div>'
            f'<div style="margin-top:4px;font-size:12px;color:{MUTED}">{e(k.get("alt", ""))}</div>{bar}</div></td>')
    satirlar = "".join(f"<tr>{''.join(hucre[i:i + 2])}</tr>" for i in range(0, len(hucre), 2))
    return f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="margin-top:22px">{satirlar}</table>'


def _tablo(basliklar, satirlar, sag=()):
    th = "".join(
        f'<td style="padding:0 8px 8px;font-size:11px;font-weight:700;letter-spacing:0.5px;text-transform:uppercase;color:{FAINT};'
        f'text-align:{"right" if i in sag else "left"};white-space:nowrap">{e(b)}</td>' for i, b in enumerate(basliklar))
    tr = ""
    for s in satirlar:
        tr += "<tr>" + "".join(
            f'<td style="padding:11px 8px;border-top:1px solid {LINE};font-size:14px;line-height:20px;color:{INK};'
            f'text-align:{"right" if i in sag else "left"};vertical-align:middle">{c}</td>' for i, c in enumerate(s)) + "</tr>"
    return f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" ><tr>{th}</tr>{tr}</table>'


def _liste(ogeler, renk):
    out = ""
    for o in ogeler:
        ayr = f'<div style="margin-top:3px;font-size:13px;line-height:19px;color:{MUTED}">{o["ayrinti"]}</div>' if o.get("ayrinti") else ""
        zaman = f'<span style="float:right;font-size:12px;color:{FAINT};margin-left:8px">{e(o["zaman"])}</span>' if o.get("zaman") else ""
        out += (f'<div style="padding:12px 0;border-top:1px solid {LINE}">'
                f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0"><tr>'
                f'<td width="14" style="vertical-align:top;padding-top:7px"><div style="width:7px;height:7px;border-radius:4px;background:{renk}"></div></td>'
                f'<td style="vertical-align:top">{zaman}<div style="font-size:14px;line-height:21px;font-weight:600;color:{INK}">{e(o["baslik"])}</div>{ayr}</td>'
                f'</tr></table></div>')
    return out


def _metin_kisa(s, satir=3, uzunluk=260):
    s = "\n".join([x for x in str(s).strip().splitlines() if x.strip()][:satir])
    if len(s) > uzunluk:
        s = s[:uzunluk].rsplit(" ", 1)[0] + "…"
    return e(s).replace("\n", "<br>")


def rapor(v):
    """v: izle.py'nin topladığı veri (bkz. izle.rapor_verisi)."""
    g = ""
    g += _baslik(v["ust"], v["baslik"])
    g += "".join(f'<p style="margin:14px 0 0;font-size:15px;line-height:24px;color:#3b3631">{e(p)}</p>' for p in v["ozet"])

    if v["gerekenler"]:
        maddeler = "".join(f'<li style="margin:6px 0 0;font-size:14px;line-height:21px">{x}</li>' for x in v["gerekenler"])
        g += (f'<div style="margin-top:20px;padding:16px 18px;border-radius:12px;background:#fff4e6;border:1px solid #ffd9ad">'
              f'<div style="font-size:14px;font-weight:700;color:#a14d00">Sizden gerekenler</div>'
              f'<ul style="margin:4px 0 0;padding-left:18px;color:#5c3300">{maddeler}</ul></div>')
    else:
        g += (f'<div style="margin-top:20px;padding:12px 16px;border-radius:12px;background:#e9f6ef;font-size:14px;'
              f'font-weight:600;color:#0f6b45">Bugün sizden bir şey gerekmiyor.</div>')

    g += _kartlar(v["kpi"])

    if v["reklamlar"]:
        satir = [[f'<div style="font-weight:600">{e(r["ad"])}</div>'
                  f'<div style="margin-top:4px;font-size:12px;color:{MUTED}">{rozet(r["durum"])}&nbsp; {e(r["yer"])}</div>',
                  f'<div style="white-space:nowrap">{e(r["sonuc"])}</div><div style="font-size:12px;color:{MUTED}">{sayi(r["ziyaret"])} tıklama</div>',
                  f'<div style="font-weight:600;white-space:nowrap">{tl(r["harcama"])}</div>'] for r in v["reklamlar"]]
        g += _bolum("Reklamlar", _tablo(["Reklam", "Sonuç", "Harcama"], satir, sag=(1, 2)),
                    "Kampanya başından bu yana, en çok harcayandan aza")

    if v["form_kisiler"]:
        satir = [[f'<div style="font-weight:600">{e(k["ad"])}</div><div style="font-size:12px;color:{MUTED}">{e(k["kurum"])}</div>',
                  f'<a href="tel:{e(k["tel"])}" style="color:{BLUE};text-decoration:none;white-space:nowrap">{e(k["tel"])}</a>',
                  e(k["zaman"])] for k in v["form_kisiler"]]
        icerik = _tablo(["Kişi", "Telefon", "Saat"], satir, sag=(2,))
    else:
        icerik = _bos("Son 24 saatte formu dolduran olmadı.")
    g += _bolum("Formu dolduranlar", icerik, "Son 24 saat. Aramak için numaraya dokunun.")

    ig = v["instagram"]
    g += _bolum("Instagram paylaşımları", _liste(ig, "#c13584") if ig else _bos("Son 24 saatte paylaşım bilgisi gelmedi."))

    dg = v["degisiklikler"]
    g += _bolum("Otomatik değişiklikler", _liste(dg, BLUE) if dg else _bos("Son 24 saatte otomatik bir değişiklik yapılmadı."),
                "Bütçe, reklam ve kitle ayarlarında sistemin yaptıkları")

    if v["uyarilar"]:
        g += _bolum("Uyarılar", _liste(v["uyarilar"], ORANGE))

    return _sayfa(v["onbaslik"], g, v["tarih"])


def acil(baslik, metin):
    g = _baslik("Acil bildirim", baslik)
    g += (f'<div style="margin-top:18px;padding:16px 18px;border-radius:12px;background:{CREAM};font-size:14px;'
          f'line-height:22px;color:#3b3631;white-space:pre-wrap;word-break:break-word">{e(metin.strip()[:3000])}</div>')
    return _sayfa(baslik, g)
