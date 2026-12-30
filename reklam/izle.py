"""Günlük izleme: her sabah 10:00'da (İstanbul) rapor e-postası + kötü giden reklamı duraklatma.

Mustafa (8 Aralık): bütün haberler bu tek e-postada toplanır (gün içi değişiklikler olay
günlüğünden gelir, bkz. olay.py); tasarımlı, okunabilir HTML (rapor_html.py); günde bir kez.
Mustafa (30 Aralık): e-posta İstanbul saatiyle 10:00'da gelir; yayında reklam yoksa hiç gönderilmez.
GitHub zamanlayıcısı saatlerce gecikebildiği için (30 Aralık: 7 saate yakın) iş gece boyunca birçok
kez başlatılır; ilk başlayan 10:00'a kadar bekler, veriyi o an toplayıp gönderir.
KONTROL=1: yalnızca yayında reklam olup olmadığını yazar, e-posta göndermez, hiçbir şeyi değiştirmez.
DENEME=1: beklemez, konu "[Deneme]" ile başlar, reklam duraklatmaz, gün işareti koymaz.
"""
import datetime as dt, os, re, sys, time, traceback
from meta import AD_ACCOUNT, CAMPAIGN_NAME, TOKEN, get, post, get_all, MetaError
import mailer, olay, rapor_html
from rapor_html import tl, sayi

DENEME = os.environ.get("DENEME") == "1"
KONTROL = os.environ.get("KONTROL") == "1"
TR = dt.timezone(dt.timedelta(hours=3))
GONDERIM = dt.time(10, 0)
MIN_DAYS, MIN_IMPR, MIN_CTR = 3, 1500, 0.5   # otomatik duraklatma kuralı
TOKEN_WARN_DAYS = 7
FORM_CAMP = "KresApp | Anında form | Aralık 26 (API)"
KARAR_CAMP = "KresApp | Karar vericiler | /basla (API)"
FORM_ID = "1176089431737259"
FORM_PAGE = "1506468325882247"
PIXEL = "1673143057494621"
REG_TYPES = ("offsite_conversion.fb_pixel_complete_registration", "complete_registration")
AYLAR = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]
GUNLER = ["Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar"]

# Reklam adlarındaki kodlar yerine tanınır adlar
REKLAM_ADLARI = [
    ("I-", "Akşam çıkışı (müdür)"), ("H-", "Aidat takibi (kurucu)"), ("G", "Mesaj yükünden kurtulun"),
    ("F", "Kapıda kartla giriş (müdür)"), ("E", "KresApp tanıtımı (sunucu)"), ("D-", "Tek uygulama"),
    ("C", "Ekran görüntülü tanıtım"), ("B", "Ekran görüntülü tanıtım"), ("A", "Ekran görüntülü tanıtım"),
]
log = []


def say(s=""):
    print(s, flush=True)
    log.append(s)


def act(row, types):
    return sum(int(float(a["value"])) for a in row.get("actions", []) or [] if a.get("action_type") in types)


def tarih_tr(d):
    return f"{d.day} {AYLAR[d.month - 1]}"


def reklam_adi(ad):
    kod = ad.split("|")[0].strip()
    for on, isim in REKLAM_ADLARI:
        if kod.startswith(on):
            return isim
    return re.sub(r"[-_]", " ", kod)


def durum_kodu(st):
    if st == "ACTIVE":
        return "yayinda"
    if st in ("PENDING_REVIEW", "IN_PROCESS", "PREAPPROVED"):
        return "inceleniyor"
    if st in ("DISAPPROVED", "WITH_ISSUES"):
        return "reddedildi"
    return "duraklatildi"


def kampanya(ad):
    c = [c for c in get_all(f"{AD_ACCOUNT}/campaigns", fields="id,name,effective_status,lifetime_budget")
         if c["name"] == ad and c["effective_status"] not in ("DELETED", "ARCHIVED")]
    return c[0] if c else None


def jeton_uyarisi():
    try:
        d = get("debug_token", input_token=TOKEN).get("data", {})
    except MetaError as e:
        return f"Meta bağlantı jetonunun durumu okunamadı ({str(e)[:80]})."
    if not d.get("is_valid", True):
        return "Meta bağlantı jetonu geçersiz; reklamlar yönetilemiyor. Yeni jeton gerekiyor."
    exp = d.get("expires_at") or 0
    if exp:
        kalan = (dt.datetime.fromtimestamp(exp, dt.timezone.utc) - dt.datetime.now(dt.timezone.utc)).days
        if kalan <= TOKEN_WARN_DAYS:
            return f"Meta bağlantı jetonunun süresi {kalan} gün içinde doluyor; yenilenmesi gerekiyor."
    return None


def form_kisileri():
    import meta
    ptok = get(FORM_PAGE, fields="access_token").get("access_token")
    eski, meta.TOKEN = meta.TOKEN, ptok
    try:
        since = int((dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=1)).timestamp())
        ls = get(f"{FORM_ID}/leads", fields="created_time,field_data",
                 filtering=[{"field": "time_created", "operator": "GREATER_THAN", "value": since}]).get("data", [])
    finally:
        meta.TOKEN = eski
    out = []
    for l in ls:
        f = {d["name"]: ", ".join(d.get("values", [])) for d in l.get("field_data", [])}
        t = dt.datetime.strptime(l["created_time"][:19], "%Y-%m-%dT%H:%M:%S").replace(tzinfo=dt.timezone.utc).astimezone(TR)
        out.append({"ad": f.get("full_name", "?"), "tel": f.get("phone_number", ""), "kurum": f.get("kurum_adi", ""),
                    "zaman": f"{t:%H:%M}" if t.date() == dt.datetime.now(TR).date() else f"dün {t:%H:%M}"})
    return out


ADIMLAR = {"typing": "yazdı, göndermedi", "submit": "butona bastı", "otp_failed": "SMS gitmedi",
           "otp_sent": "SMS gitti, kod girilmedi", "completed": "kayıt tamamlandı"}


def yarim_formlar():
    """kres.app/basla formuna yazılanlar (son 24 saat). Anahtar yoksa ya da sunucuda uç yoksa None.
    Kişisel veri yalnızca e-postaya gider, günlüğe yazılmaz."""
    import json, urllib.request
    tok = os.environ.get("LEAD_EXPORT_TOKEN", "").strip()
    if not tok:
        return None
    req = urllib.request.Request("https://kres.app/api/onboarding/partial-leads?hours=24",
                                 headers={"X-Lead-Export-Token": tok, "User-Agent": "kresapp-rapor"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            items = json.load(r).get("items", [])
    except Exception:
        say("Yarım kalan form kayıtları okunamadı (sunucu henüz hazır olmayabilir).")
        return None
    out = []
    for it in items:
        if not (it.get("phone") or it.get("full_name") or it.get("organization_name")):
            continue
        try:
            t = dt.datetime.fromisoformat(str(it.get("updated_at", "")).replace("Z", "+00:00")).astimezone(TR)
            zaman = f"{t:%H:%M}" if t.date() == dt.datetime.now(TR).date() else f"dün {t:%H:%M}"
        except ValueError:
            zaman = ""
        adim = ADIMLAR.get(it.get("stage"), it.get("stage") or "")
        if it.get("stage") == "otp_failed" and it.get("otp_error"):
            adim += f" ({it['otp_error']})"
        if it.get("in_app_browser"):
            adim += f" · {it['in_app_browser']} tarayıcısı"
        out.append({"ad": it.get("full_name") or "?", "kurum": it.get("organization_name") or "",
                    "tel": it.get("phone") or "", "adim": adim, "stage": it.get("stage"), "zaman": zaman})
    say(f"Yarım kalan form kayıtları: {len(out)}")
    return out


def site_kayitlari(baslangic):
    n = 0
    for row in get(f"{PIXEL}/stats", aggregation="event", start_time=int(baslangic.timestamp()),
                   end_time=int(dt.datetime.now(dt.timezone.utc).timestamp())).get("data", []):
        n += sum(int(d.get("count", 0)) for d in row.get("data", []) if d.get("value") == "CompleteRegistration")
    return n


def otomatik_duraklat(ins_by_ad, ads, yas):
    """3. günden sonra, en az 1500 gösterimde tıklama oranı %0,5'in altındaysa ve iyi giden
    başka reklam varsa duraklat."""
    aktif = [(a, int(ins_by_ad.get(a["id"], {}).get("impressions", 0)),
              float(ins_by_ad.get(a["id"], {}).get("inline_link_click_ctr", 0) or 0))
             for a in ads if a["effective_status"] == "ACTIVE"]
    if yas < MIN_DAYS or len(aktif) < 2:
        return
    iyi = [x for x in aktif if x[1] >= MIN_IMPR and x[2] >= MIN_CTR]
    for a, impr, ctr in list(aktif):
        if impr >= MIN_IMPR and ctr < MIN_CTR and iyi and len(aktif) > 1:
            if not DENEME:
                post(a["id"], status="PAUSED")
                olay.kaydet("reklam", f"Duraklatıldı: {reklam_adi(a['name'])}",
                            f"Tıklama oranı %{ctr:.2f} ({sayi(impr)} gösterim), %{MIN_CTR} sınırının altında. "
                            "Bütçe diğer reklamlara kayar.")
            aktif = [x for x in aktif if x[0]["id"] != a["id"]]


def rapor_verisi():
    simdi = dt.datetime.now(TR)
    gerekenler, uyarilar = [], []
    j = jeton_uyarisi()
    if j:
        gerekenler.append(rapor_html.e(j))

    ana, form, karar = kampanya(CAMPAIGN_NAME), kampanya(FORM_CAMP), kampanya(KARAR_CAMP)
    reklamlar, toplam_butce, harcama, dun_harcama = [], 0.0, 0.0, 0.0
    ziyaret = dun_ziyaret = tik = kayit_reklam = lead = dun_lead = 0
    bitis, baslangic, yas = None, None, 0

    for c, yer_ana in ((karar, "Karar vericiler"), (ana, "Site reklamı"), (form, "Anında form")):
        if not c:
            continue
        sets = get_all(f"{c['id']}/adsets", fields="id,name,start_time,end_time,effective_status,lifetime_budget")
        butce = int(c.get("lifetime_budget") or 0) / 100 or sum(int(s.get("lifetime_budget") or 0) for s in sets) / 100
        harcama_once = harcama
        if c is ana and sets:
            baslangic = dt.datetime.fromisoformat(re.sub(r"([+-]\d\d)(\d\d)$", r"\1:\2", sets[0]["start_time"]))
            yas = (dt.datetime.now(dt.timezone.utc) - baslangic).days
        for s in sets:
            if s.get("end_time"):
                b = dt.datetime.fromisoformat(re.sub(r"([+-]\d\d)(\d\d)$", r"\1:\2", s["end_time"])).astimezone(TR)
                bitis = max(bitis, b) if bitis else b
        ins = get(f"{c['id']}/insights", level="ad", date_preset="maximum",
                  fields="ad_id,spend,impressions,inline_link_clicks,inline_link_click_ctr,actions").get("data", [])
        by_ad = {r["ad_id"]: r for r in ins}
        dun = (get(f"{c['id']}/insights", date_preset="yesterday", fields="spend,actions").get("data") or [{}])[0]
        dun_harcama += float(dun.get("spend", 0))
        ads = get_all(f"{c['id']}/ads", fields="id,name,effective_status,adset_id")
        set_adi = {s["id"]: s["name"] for s in sets}
        for a in ads:
            r = by_ad.get(a["id"], {})
            sp = float(r.get("spend", 0))
            harcama += sp
            z, k, ld = act(r, ("landing_page_view",)), act(r, REG_TYPES), act(r, ("lead",))
            ziyaret += z
            tik += int(r.get("inline_link_clicks", 0))
            kayit_reklam += k
            lead += ld
            if sp <= 0 and a["effective_status"] != "ACTIVE":
                continue
            yer = yer_ana + (" · sayfa sahipleri" if "sayfa" in set_adi.get(a["adset_id"], "").lower() else "")
            sonuc = f"{ld} form" if c is form else (f"{k} kayıt" if k else f"{z} ziyaret")
            reklamlar.append({"ad": reklam_adi(a["name"]), "yer": yer, "durum": durum_kodu(a["effective_status"]),
                              "ziyaret": int(r.get("inline_link_clicks", 0)), "sonuc": sonuc, "harcama": sp,
                              "_puan": ld * 3 + k * 5 + z * 0.1})
        # durdurulmuş kampanyanın kalan bütçesi harcanmayacak: yalnız harcananı say
        toplam_butce += butce if c["effective_status"] == "ACTIVE" else (harcama - harcama_once)
        if c is not form:
            dun_ziyaret += act(dun, ("landing_page_view",))
        if c is ana:
            otomatik_duraklat(by_ad, ads, yas)
        else:
            dun_lead += act(dun, ("lead",))
        # 15 Aralık: anında form Mustafa'nın isteğiyle kapalı, uyarma
        # 16 Aralık: eski site kampanyası bilerek kapalı; yayında olması gereken karar vericiler kampanyası
        if c is karar and c["effective_status"] != "ACTIVE" and bitis and bitis > simdi:
            gerekenler.append(f"<b>{rapor_html.e(yer_ana)}</b> kampanyası şu an yayında değil. "
                              "Bilerek durdurulmadıysa haber verin.")

    reklamlar.sort(key=lambda r: -r["harcama"])

    # İl dağılımı (Meta'nın konum tahmini; IP kaydı tutulmaz). Yalnız toplu sayılar.
    iller = []
    if karar:
        try:
            satirlar = get_all(f"{karar['id']}/insights", date_preset="maximum", breakdowns="region",
                               fields="impressions,inline_link_clicks", limit=200)
            for r in satirlar:
                g = int(r.get("impressions", 0))
                if g:
                    iller.append({"il": (r.get("region") or "Bilinmiyor").replace(" Province", ""),
                                  "gosterim": g, "tik": int(r.get("inline_link_clicks", 0))})
            iller.sort(key=lambda x: (-x["gosterim"], x["il"]))
        except Exception as e:
            uyarilar.append({"baslik": "İl dağılımı okunamadı", "ayrinti": rapor_html.e(str(e)[:140])})
    try:
        site = site_kayitlari(baslangic or dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=30))
    except Exception:
        site = None
    kayit = max(kayit_reklam, site or 0)

    try:
        kisiler = form_kisileri()
    except Exception as e:
        kisiler = []
        uyarilar.append({"baslik": "Formu dolduranlar okunamadı", "ayrinti": rapor_html.e(str(e)[:140])})
    if kisiler:
        gerekenler.insert(0, f"Formu dolduran <b>{len(kisiler)} kişiyi</b> arayın (telefonları aşağıda).")
    yarim = yarim_formlar()
    aranacak = [y for y in (yarim or []) if y["tel"] and y["stage"] != "completed"]
    if aranacak:
        gerekenler.insert(0, f"Formu yarıda bırakan <b>{len(aranacak)} kişiyi</b> arayın (telefonları aşağıda).")

    if ziyaret >= 50 and kayit == 0:
        uyarilar.append({"baslik": f"{sayi(ziyaret)} site ziyaretine rağmen hiç deneme kaydı yok",
                         "ayrinti": "Ziyaretçilerin çoğu Instagram'ın içindeki tarayıcıdan geliyor; kayıt formu orada "
                                    "takılıyor olabilir. Telefonunuzda Instagram'dan kres.app'i açıp kaydı bir kez "
                                    "denemenizi öneririz."})
    elif ziyaret >= 100 and kayit / ziyaret < 0.005:
        uyarilar.append({"baslik": "Siteye gelenlerin çok azı kayıt oluyor",
                         "ayrinti": f"{sayi(ziyaret)} ziyarette {kayit} kayıt. Kayıt akışını gözden geçirmekte fayda var."})
    if tik >= 50 and ziyaret / max(tik, 1) < 0.4:
        uyarilar.append({"baslik": "Tıklayanların çoğu sayfa açılmadan çıkıyor",
                         "ayrinti": "Sitenin telefonda açılış hızı kontrol edilmeli."})

    # Gün içi olaylar (olay günlüğü)
    ig, degisiklik, goruldu = [], [], set()
    for o in reversed(olay.son_olaylar(24)):
        if str(o.get("kategori", "")).startswith("_"):
            continue
        anahtar = (o.get("kategori"), o["baslik"])
        if anahtar in goruldu:      # aynı olay birden çok kez olduysa en yenisi yeter
            continue
        goruldu.add(anahtar)
        t = dt.datetime.fromisoformat(o["zaman"]).astimezone(TR)
        oge = {"baslik": o["baslik"], "ayrinti": rapor_html._metin_kisa(o.get("ayrinti", "")),
               "zaman": f"{t:%H:%M}" if t.date() == simdi.date() else f"dün {t:%H:%M}"}
        if o.get("kategori") == "instagram":
            ig.append(oge)
        elif o.get("kategori") == "hata" or o.get("onem") in ("uyari", "acil"):
            uyarilar.append(oge)
            if o.get("gereken"):
                gerekenler.append(rapor_html.e(o["gereken"]))
        else:
            degisiklik.append(oge)

    # Instagram bölümü: "Düzenli Instagram paylaşımları" işinin özeti (instagram/yayin/ozet.py)
    try:
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "instagram", "yayin"))
        from ozet import instagram_bolumu
        onceki = None
        for l in instagram_bolumu():
            if not l.strip() or l.strip() == "INSTAGRAM":
                continue
            if l.startswith("  - ") and onceki is not None:
                onceki["ayrinti"] += ("<br>" if onceki["ayrinti"] else "") + rapor_html.e(l[4:])
                continue
            oge = {"baslik": l.replace("Haber: ", "").strip(), "ayrinti": ""}
            if l.startswith("YAYINLANAMAYAN"):
                oge["baslik"] = "Instagram'da yayınlanamayan paylaşım: " + l.split(":", 1)[-1].strip()
                uyarilar.append(oge)
            else:
                ig.append(oge)
            onceki = oge
    except Exception as e:
        ig.append({"baslik": "Instagram bilgisi alınamadı", "ayrinti": rapor_html.e(str(e)[:120])})

    kalan = max(0.0, toplam_butce - harcama)
    kalan_gun = max(1, (bitis.date() - simdi.date()).days + 1) if bitis else 0
    oran = 100 * harcama / toplam_butce if toplam_butce else 0
    ozet = [f"Dün reklamlara {tl(dun_harcama)} harcandı; {sayi(dun_ziyaret)} kişi siteye geldi, "
            f"{sayi(dun_lead)} kişi formu doldurdu."]
    if bitis:
        ozet.append(f"Bütçenin %{oran:.0f}'i kullanıldı. Kalan {tl(kalan)}, {tarih_tr(bitis)} sonuna kadar "
                    f"günde ortalama {tl(kalan / kalan_gun)} harcanacak.")
    en_iyi = max(reklamlar, key=lambda r: r["_puan"], default=None)
    if en_iyi and en_iyi["_puan"] > 0:
        ozet.append(f"Şu an en iyi sonuç veren reklam: “{en_iyi['ad']}” ({en_iyi['yer'].lower()}).")

    kpi = [
        {"etiket": "Harcama", "deger": tl(harcama), "ilerleme": oran,
         "alt": f"{tl(toplam_butce)} bütçenin %{oran:.0f}'i · dün {tl(dun_harcama)}"},
        {"etiket": "Formu dolduran", "deger": sayi(lead), "alt": f"dün +{sayi(dun_lead)}"},
        {"etiket": "Site ziyareti", "deger": sayi(ziyaret), "alt": f"dün +{sayi(dun_ziyaret)}"},
        {"etiket": "Deneme kaydı", "deger": sayi(kayit),
         "alt": f"reklamdan {kayit_reklam}" + (f" · sitede toplam {site}" if site is not None else "")},
    ]
    return {
        "tarih": f"{simdi.day} {AYLAR[simdi.month - 1]} {simdi.year}, {GUNLER[simdi.weekday()]}",
        "ust": "Günlük rapor", "baslik": "Reklamlar ve paylaşımlar",
        "onbaslik": " ".join(ozet)[:140],
        "ozet": ozet, "gerekenler": gerekenler, "kpi": kpi, "reklamlar": reklamlar,
        "form_kisiler": kisiler, "yarim_formlar": yarim, "iller": iller, "instagram": ig, "degisiklikler": degisiklik, "uyarilar": uyarilar,
        "_konu": f"{tl(dun_harcama)} harcama, {sayi(dun_ziyaret)} ziyaret, {sayi(dun_lead)} form",
    }


def duz_metin(v):
    s = [v["tarih"], ""] + v["ozet"] + [""]
    if v["gerekenler"]:
        s += ["Sizden gerekenler:"] + [" - " + re.sub("<[^>]+>", "", x) for x in v["gerekenler"]] + [""]
    s += [f"{k['etiket']}: {k['deger']} ({k['alt']})" for k in v["kpi"]] + [""]
    s += [f"{k['ad']} | {k['tel']} | {k['kurum']} | {k['zaman']}" for k in v["form_kisiler"]]
    if v.get("iller"):
        s += ["", "İllere göre (karar vericiler kampanyası, başından beri):"]
        s += [f"{k['il']}: {k['gosterim']} gösterim, {k['tik']} tıklama" for k in v["iller"][:10]]
    if v.get("yarim_formlar"):
        s += ["", "Formu yarıda bırakanlar:"]
        s += [f"{k['ad']} | {k['tel']} | {k['kurum']} | {k['adim']} | {k['zaman']}" for k in v["yarim_formlar"]]
    return "\n".join(s)


def yayinda_reklam_sayisi():
    """Şu an gerçekten yayında olan reklamlar. Süresi biten setlerin reklamlarını Meta ACTIVE
    göstermeye devam ettiği için set bitişi de kontrol edilir."""
    simdi = dt.datetime.now(dt.timezone.utc)
    n = 0
    for a in get_all(f"{AD_ACCOUNT}/ads", fields="id,effective_status,adset{end_time}",
                     effective_status=["ACTIVE"], limit=100):
        if a.get("effective_status") != "ACTIVE":
            continue
        bitis = (a.get("adset") or {}).get("end_time")
        if bitis and dt.datetime.strptime(bitis, "%Y-%m-%dT%H:%M:%S%z") <= simdi:
            continue
        n += 1
    print(f"Yayında olan reklam: {n}", flush=True)
    return n


def bugun_gonderildi_mi():
    bugun = dt.datetime.now(TR).date()
    return any(o.get("kategori") == "_rapor" and dt.datetime.fromisoformat(o["zaman"]).astimezone(TR).date() == bugun
               for o in olay.son_olaylar(20))


def bekle():
    hedef = dt.datetime.combine(dt.datetime.now(TR).date(), GONDERIM, TR)
    sn = (hedef - dt.datetime.now(TR)).total_seconds()
    if sn > 0:
        print(f"10:00'a kadar bekleniyor ({sn / 60:.0f} dk)", flush=True)
        time.sleep(sn)


if __name__ == "__main__":
    if KONTROL:
        yayinda_reklam_sayisi()
        sys.exit(0)
    reklam_var = False
    try:
        if not DENEME:
            if bugun_gonderildi_mi():
                print("Bugünün raporu zaten gönderildi.")
                sys.exit(0)
            # Reklam yoksa beklemeden çık; sabah açılırsa sonraki çalışma yakalar.
            # 10:00'da bir daha bakılır: gece durdurulan reklam için e-posta gitmesin.
            if not yayinda_reklam_sayisi():
                print("Yayında reklam yok, e-posta gönderilmedi.")
                sys.exit(0)
            bekle()
            if not yayinda_reklam_sayisi():
                print("Yayında reklam yok, e-posta gönderilmedi.")
                sys.exit(0)
            reklam_var = True
        v = rapor_verisi()
        html = rapor_html.rapor(v)
        with open("/tmp/rapor.html", "w", encoding="utf-8") as f:
            f.write(html)
        simdi = dt.datetime.now(TR)
        konu = f"KresApp · {simdi.day} {AYLAR[simdi.month - 1]}: {v['_konu']}"
        if v["gerekenler"]:
            konu = "Sizden bir adım gerekiyor · " + konu
        if DENEME:
            konu = "[Deneme] " + konu
        mailer.send_html(konu, html, duz_metin(v))
        if not DENEME:
            olay.kaydet("_rapor", "Sabah raporu gönderildi")
    except Exception as e:
        traceback.print_exc()
        print("\n".join(log))
        if not (reklam_var or DENEME):
            sys.exit(1)     # reklam durumu okunamadı; iş akışının hata adımı (hata_bildir.py) haber verir
        mailer.acil("Sabah raporu hazırlanamadı",
                    "Bugünkü 10:00 raporu oluşturulurken bir sorun çıktı; reklamlarınız yayında devam ediyor.",
                    ["Şu an bir şey yapmanız gerekmiyor. Yarın da gelmezse proje sohbetine “düzelt” yazın."],
                    "Yalnızca bugünkü özet e-postası.",
                    f"https://github.com/kresapptr/KresApp/actions/runs/{os.environ.get('GITHUB_RUN_ID', '')}")
        sys.exit(1)
