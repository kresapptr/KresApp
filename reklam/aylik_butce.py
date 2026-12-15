"""Her ay yeni reklam bütçesi (Mustafa, 8 Aralık: Ocak 2027'den itibaren her ay 5000 TL;
14 Aralık güncellemesi: Ocak'tan itibaren aylık 1000 TL).

TEK KAMPANYA: aylık tutar iki kampanyaya yetmiyorsa (AYLIK < 2 × TABAN) bütün tutar anında
form kampanyasına gider, ana kampanya DURAKLATILIR. Meta bir set için günde ~52 TL istediği için
form seti ayın tamamına değil, tutarın yettiği gün kadar (ayın 1'inden itibaren) yayında kalır.

Ayın son günü 23:30 (TR) civarı çalışır. Ertesi gün ayın 1'i değilse hiçbir şey yapmaz
(ZORLA=1 ile atlanır). Biten ayın sonuçlarına göre aylık tutarı ana kampanya ile anında
form kampanyası arasında böler, iki kampanyanın toplam (lifetime) bütçesine "şimdiye kadar
harcanan + bu ayın payı" yazar ve reklam setlerinin bitişini yeni ayın son gününe uzatır.
KURU=1 ise yalnızca hesaplar, hiçbir şey yazmaz. Sonucu e-postayla bildirir.
"""
import os, sys, calendar, datetime as dt
from meta import AD_ACCOUNT, CAMPAIGN_NAME, get, post, get_all, MetaError
import mailer

AYLIK = int(os.environ.get("AYLIK_BUTCE_TL", "5000"))
FORM_CAMP = "120250590047400320"
FORM_SET = "120250590061720320"  # form bütçesi set düzeyinde (kampanya CBO değil)
TABAN = 1700          # Meta'nın bir set için ayda istediği asgari ~1.650 TL
KURU = os.environ.get("KURU") == "1"
ZORLA = os.environ.get("ZORLA") == "1"
TR = dt.timezone(dt.timedelta(hours=3))
REG_TYPES = ("offsite_conversion.fb_pixel_complete_registration", "complete_registration")


def act(row, types):
    return sum(int(float(a.get("value", 0))) for a in row.get("actions", []) if a.get("action_type") in types)


def insights(cid, since, until):
    rows = get(f"{cid}/insights", fields="spend,actions",
               time_range=f'{{"since":"{since}","until":"{until}"}}').get("data", [])
    return rows[0] if rows else {}


def toplam_harcama(cid):
    rows = get(f"{cid}/insights", fields="spend", date_preset="maximum").get("data", [])
    return float(rows[0]["spend"]) if rows else 0.0


def pay_hesapla(main_spend, regs, form_spend, leads):
    if regs and leads:
        v_main, v_form = regs / main_spend, leads / form_spend
        share = v_form / (v_form + v_main)
        neden = f"kayıt başı {main_spend / regs:.0f} TL, form başı {form_spend / leads:.0f} TL"
    elif leads:
        share, neden = 0.65, "ana kampanyadan kayıt yok, formdan kişi geldi"
    elif regs:
        share, neden = 0.40, "formdan kişi yok, ana kampanyadan kayıt geldi"
    else:
        share, neden = 0.55, "iki tarafta da sonuç yok, varsayılan dağılım"
    share = min(0.75, max(0.35, share))
    form = round(AYLIK * share / 50) * 50
    form = min(AYLIK - TABAN, max(TABAN, form))
    return AYLIK - form, form, neden


def uygula(cid, yeni_ay_payi, bitis, rapor, butce_id=None):
    spent = toplam_harcama(cid)
    yeni = int(round(spent + yeni_ay_payi))
    adsets = [a for a in get_all(f"{cid}/adsets", fields="id,name,effective_status")
              if a["effective_status"] not in ("DELETED", "ARCHIVED")]
    rapor.append(f"  toplam harcanan {spent:.0f} TL → yeni toplam bütçe {yeni} TL (bu ay {yeni_ay_payi} TL), bitiş {bitis[:10]}")
    if KURU:
        return
    post(butce_id or cid, lifetime_budget=yeni * 100)  # önce bütçe, sonra bitiş
    for a in adsets:
        post(a["id"], end_time=bitis)


def tek_kampanya(mid, ay_bas, son_gun, ay_adi, mi, fi, gecen_bas, bugun):
    gun = max(1, min(son_gun, AYLIK // GUNLUK_TABAN))
    bitis = f"{ay_bas.year}-{ay_bas.month:02d}-{gun:02d}T23:59:00+0300"
    ms, fs = float(mi.get("spend", 0)), float(fi.get("spend", 0))
    regs, leads = act(mi, REG_TYPES), act(fi, ("lead",))
    rapor = [f"{ay_adi} {ay_bas.year} reklam bütçesi: {AYLIK} TL" + (" (DENEME, hiçbir şey değişmedi)" if KURU else ""),
             f"Biten ay ({gecen_bas} – {bugun}): ana kampanya {ms:.0f} TL, {regs} deneme kaydı; "
             f"form reklamı {fs:.0f} TL, {leads} form dolduran.",
             f"Tutar iki kampanyaya yetmediği için tamamı anında form reklamına gidiyor, ana kampanya duraklatılıyor.",
             f"Meta'nın günlük alt sınırı yüzünden form reklamı ayın 1'inden {gun}'ine kadar yayında kalır.", "", "Form reklamı:"]
    hata = []
    try:
        uygula(FORM_CAMP, AYLIK, bitis, rapor, FORM_SET)
        if not KURU:
            post(FORM_CAMP, status="ACTIVE")
    except MetaError as e:
        hata.append(str(e))
        rapor.append(f"  HATA: {str(e)[:300]}")
    rapor += ["", "Ana kampanya: duraklatıldı" + (" (deneme)" if KURU else "")]
    if not KURU:
        try:
            post(mid, status="PAUSED")
        except MetaError as e:
            hata.append(str(e))
            rapor.append(f"  HATA: {str(e)[:300]}")
    body = "\n".join(rapor)
    print(body)
    if not KURU:
        mailer.send(f"KresApp reklam: {ay_adi} bütçesi {AYLIK} TL" + (" — HATA, kontrol edin" if hata else ""), body)
    if hata:
        sys.exit(1)


def main():
    now = dt.datetime.now(TR)
    yarin = (now + dt.timedelta(days=1)).date()
    if yarin.day != 1 and not ZORLA:
        print("Bugün ayın son günü değil, çıkılıyor.")
        return
    if get(FORM_CAMP, fields="status").get("status") == "PAUSED":
        # Mustafa, 15 Aralık: form reklamları durduruldu. Yeni ay bütçesini kendiliğinden açmasın;
        # sabah mailine not düşer, karar Mustafa'nın.
        import mailer
        mailer.send("KresApp reklam: yeni ay bütçesi uygulanmadı",
                    "Anında form kampanyası durdurulmuş olduğu için yeni ayın bütçesi otomatik dağıtılmadı. "
                    "Ana kampanya olduğu gibi duruyor; yeni ay için nasıl ilerleneceğini yazmanız yeterli.")
        return
    ay_bas = yarin if yarin.day == 1 else (now.date().replace(day=1) + dt.timedelta(days=32)).replace(day=1)
    son_gun = calendar.monthrange(ay_bas.year, ay_bas.month)[1]
    bitis = f"{ay_bas.year}-{ay_bas.month:02d}-{son_gun}T23:59:00+0300"
    gecen_bas = (ay_bas - dt.timedelta(days=1)).replace(day=1).isoformat()
    bugun = now.date().isoformat()

    main_c = [c for c in get_all(f"{AD_ACCOUNT}/campaigns", fields="id,name,effective_status")
              if c["name"] == CAMPAIGN_NAME and c["effective_status"] not in ("DELETED", "ARCHIVED")]
    if not main_c:
        sys.exit("Ana kampanya bulunamadı")
    mid = main_c[0]["id"]
    mi, fi = insights(mid, gecen_bas, bugun), insights(FORM_CAMP, gecen_bas, bugun)
    ay_adi = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos",
              "Eylül", "Ekim", "Kasım", "Aralık"][ay_bas.month - 1]
    if AYLIK < 2 * TABAN:
        return tek_kampanya(mid, ay_bas, son_gun, ay_adi, mi, fi, gecen_bas, bugun)
    ms, fs = float(mi.get("spend", 0)), float(fi.get("spend", 0))
    regs, leads = act(mi, REG_TYPES), act(fi, ("lead",))
    ana, form, neden = pay_hesapla(ms, regs, fs, leads)
    rapor = [f"{ay_adi} {ay_bas.year} reklam bütçesi: {AYLIK} TL" + (" (DENEME, hiçbir şey değişmedi)" if KURU else ""),
             f"Biten ay ({gecen_bas} – {bugun}): ana kampanya {ms:.0f} TL, {regs} deneme kaydı; "
             f"form reklamı {fs:.0f} TL, {leads} form dolduran.",
             f"Dağılım: form reklamı {form} TL, ana kampanya {ana} TL ({neden}).", "", "Ana kampanya:"]
    hata = []
    for ad, cid, pay, bid in (("Ana kampanya", mid, ana, None), ("Form reklamı", FORM_CAMP, form, FORM_SET)):
        if ad == "Form reklamı":
            rapor += ["", "Form reklamı:"]
        try:
            uygula(cid, pay, bitis, rapor, bid)
            if not KURU:
                post(cid, status="ACTIVE")  # tek kampanya döneminden dönüşte ana kampanyayı aç
        except MetaError as e:
            hata.append(f"{ad}: {e}")
            rapor.append(f"  HATA: {str(e)[:300]}")
    body = "\n".join(rapor)
    print(body)
    if not KURU:
        mailer.send(f"KresApp reklam: {ay_adi} bütçesi {AYLIK} TL" + (" — HATA, kontrol edin" if hata else ""), body)
    if hata:
        sys.exit(1)


GUNLUK_TABAN = 55  # bir reklam seti için Meta'nın günlük asgari tutarı ~52 TL


def _degismedi(durum, neden):
    """Mustafa her haberi e-postayla istiyor (8 Aralık): dağılım değişmese de kısa bilgi."""
    print(neden)
    if not KURU:
        mailer.send("KresApp reklam: bütçe kontrolü, değişiklik yok", f"{durum}\n\n{neden}")


def dagit():
    """Ay içinde yeniden dağıtım (Mustafa, 8 Aralık: sonuçlara göre otomatik ayarla).

    İki kampanyanın kalan bütçesini (toplam bütçe − toplam harcama) bu ayın sonuçlarına göre
    yeniden böler; toplam değişmez. Veri azsa dokunmaz."""
    now = dt.datetime.now(TR)
    ay_bas = now.date().replace(day=1).isoformat()
    bugun = now.date().isoformat()
    son_gun = calendar.monthrange(now.year, now.month)[1]
    kalan_gun = son_gun - now.day + 1
    main_c = [c for c in get_all(f"{AD_ACCOUNT}/campaigns", fields="id,name,status,effective_status,lifetime_budget")
              if c["name"] == CAMPAIGN_NAME and c["effective_status"] not in ("DELETED", "ARCHIVED")][0]
    if main_c.get("status") == "PAUSED":
        # tek kampanya dönemi (ana kampanya duraklatılmış): bölünecek bir şey yok, sessiz geç
        print("Ana kampanya yayında değil; yeniden dağıtım yapılmadı.")
        return
    if get(FORM_CAMP, fields="status").get("status") == "PAUSED":
        # Mustafa, 15 Aralık: form reklamları durduruldu; bütçe forma kaydırılmaz
        print("Anında form kampanyası durdurulmuş; yeniden dağıtım yapılmadı.")
        return
    form_c = get(FORM_SET, fields="id,effective_status,lifetime_budget")
    mid = main_c["id"]
    mi, fi = insights(mid, ay_bas, bugun), insights(FORM_CAMP, ay_bas, bugun)
    ms, fs = float(mi.get("spend", 0)), float(fi.get("spend", 0))
    regs, leads = act(mi, REG_TYPES), act(fi, ("lead",))
    m_top, f_top = toplam_harcama(mid), toplam_harcama(FORM_CAMP)
    m_kalan = int(main_c["lifetime_budget"]) / 100 - m_top
    f_kalan = int(form_c["lifetime_budget"]) / 100 - f_top
    kalan = m_kalan + f_kalan
    durum = (f"Bu ay: ana kampanya {ms:.0f} TL, {regs} deneme kaydı; form reklamı {fs:.0f} TL, {leads} form dolduran. "
             f"Kalan bütçe: ana {m_kalan:.0f} TL, form {f_kalan:.0f} TL ({kalan_gun} gün).")
    print(durum)
    if fs < 150 or ms < 150 or kalan_gun < 4:
        return _degismedi(durum, "Veri henüz az ya da ay bitiyor; dağılıma dokunulmadı.")
    if regs and leads:
        share = (leads / fs) / (leads / fs + regs / ms)
        neden = f"kayıt başı {ms / regs:.0f} TL, form başı {fs / leads:.0f} TL"
    elif leads:
        share, neden = 0.70, "ana kampanyadan kayıt yok, formdan kişi geliyor"
    elif regs:
        share, neden = 0.35, "formdan kişi yok, ana kampanyadan kayıt geliyor"
    else:
        return _degismedi(durum, "İki kampanyada da henüz sonuç yok; dağılıma dokunulmadı.")
    share = min(0.80, max(0.20, share))
    taban = GUNLUK_TABAN * kalan_gun
    f_yeni = min(kalan - taban, max(taban, round(kalan * share / 10) * 10))
    m_yeni = kalan - f_yeni
    if abs(f_yeni - f_kalan) < 100:
        return _degismedi(durum, f"Önerilen fark küçük (form {f_kalan:.0f} → {f_yeni:.0f} TL); dağılım değişmedi.")
    rapor = [durum, f"Yeni dağılım ({neden}): form reklamına kalan {f_yeni:.0f} TL, ana kampanyaya {m_yeni:.0f} TL. Toplam aynı."]
    if not KURU:
        # önce azalan, sonra artan kampanya: toplam hiçbir an planı aşmasın
        sira = [(mid, m_top + m_yeni), (FORM_SET, f_top + f_yeni)]
        if f_yeni < f_kalan:
            sira.reverse()
        try:
            for cid, yeni in sira:
                post(cid, lifetime_budget=int(round(yeni)) * 100)
        except MetaError as e:
            rapor.append(f"HATA: {str(e)[:300]}")
    body = "\n".join(rapor)
    print(body)
    if not KURU:
        mailer.send("KresApp reklam: bütçe dağılımı güncellendi", body)


if os.environ.get("MOD") == "dagit":
    dagit()
else:
    main()
