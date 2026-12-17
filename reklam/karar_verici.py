"""Yeni kampanya hazırlığı: yalnızca anaokulu ve kreş KARAR VERİCİLERİ (Mustafa, 16 Aralık).
KURU=1 (varsayılan): iş unvanı seçeneklerini arar, hedefleme varyantlarının tahmini kitlesini yazar. Yazma yok.
Kişisel veri yok; yalnızca Meta hedefleme seçenekleri ve kitle tahminleri."""
import json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from meta import AD_ACCOUNT, get, MetaError

ILGI_ADLARI = ["Kreş (ilk ve orta öğretim)", "anaokulu (ilk ve orta öğretim )", "Anaokulu (ilk ve orta öğretim)",
               "Erken çocukluk eğitimi (ilk ve orta öğretim)", "Montessori eğitimi", "kreş (ilk ve orta öğretim )"]
UNVAN_ARA = ["Okul Müdürü", "Müdür", "Anaokulu Müdürü", "Kreş Müdürü", "Müdür Yardımcısı", "Kurucu", "Kurucu Ortak",
             "Founder", "Co-Founder", "Owner", "Şirket Sahibi", "İşletme Sahibi", "Genel Müdür", "Preschool Director",
             "Principal", "School Principal", "Head of School", "Director", "Daycare", "Kindergarten"]
KARAR = ("müdür", "kurucu", "founder", "owner", "sahib", "principal", "director", "head of", "yönetici")


def ara(**p):
    try:
        return get("search", **p).get("data", [])
    except MetaError as e:
        print("HATA", e); return []


def tahmin(t):
    try:
        r = get(f"{AD_ACCOUNT}/reachestimate", targeting_spec=t).get("data", {})
        return f"{r.get('users_lower_bound', '?')} - {r.get('users_upper_bound', '?')}"
    except Exception as e:
        return f"tahmin alınamadı ({str(e)[:100]})"


ilgi = {}
for q in ["Kreş", "Anaokulu", "Erken çocukluk eğitimi", "Montessori eğitimi"]:
    for r in ara(type="adinterest", q=q, locale="tr_TR", limit=10):
        if r.get("name") in ILGI_ADLARI:
            ilgi[r["id"]] = r["name"]
print("İLGİ:", list(ilgi.values()))

# Arama sonuçlarından elle seçildi (16 Aralık): sahip, kurucu, genel müdür, okul / anaokulu müdürü.
UNVAN = {
    "148545535161973": "Genel Müdür", "102030369875723": "Şirket Sahibi - (Genel Müdür)",
    "140504132646838": "işletme müdürü", "149571285058030": "Genel Müdür Yardımcısı",
    "678699565558418": "ŞİRKET SAHİBİ,KURUCU", "197853656906759": "Kurucusu-Sahibi",
    "187253447972831": "şirket sahibi-yönetici", "1469590693279116": "İşletme Sahibi - İşveren",
    "138050029568986": "Owner and Founder", "125701090809960": "Founder/Manager",
    "137375286297831": "Founder & Principal", "110722838955052": "Owner", "120048014707803": "Owner-operator",
    "109288035760640": "Business Owner", "1559104057693301": "Preschool Director",
    "106622896044549": "Vice-principal", "621597494652947": "Assistant Principal",
    "1637754126444386": "K-12 School Principal", "1562586333979670": "Elementary School Principal",
}
taban = {"geo_locations": {"countries": ["TR"], "location_types": ["home", "recent"]}, "age_min": 28, "age_max": 62,
         "publisher_platforms": ["instagram"], "instagram_positions": ["stream", "story", "reels", "profile_feed"],
         "targeting_automation": {"advantage_audience": 0}}
I = {"interests": [{"id": k, "name": v} for k, v in ilgi.items()]}
U = {"work_positions": [{"id": k, "name": v} for k, v in UNVAN.items()]}
HEDEF = {**taban, "flexible_spec": [I, U]}
print("Hedef: (anaokulu/kreş ilgi alanı) VE (sahip/kurucu/müdür unvanı), 28-62 yaş, Türkiye, Instagram")
print("Tahmini kitle:", tahmin(HEDEF))

# ---- Kurulum: yalnızca KURU=0 ile. Her şey DURAKLATILMIŞ kurulur, harcama olmaz.
import datetime as dt
from meta import post, get_all
KURU = os.environ.get("KURU", "1") == "1"
AD = "KresApp | Karar vericiler | /basla (API)"
BUTCE = int(os.environ.get("BUTCE_TL", "3000"))
BITIS = os.environ.get("BITIS", "2027-01-10T23:59:00+0300")
KAYNAK = ["F2-video-sunucu-2", "E3-video-sunucu", "J-video-servis"]

mevcut = [c for c in get_all(f"{AD_ACCOUNT}/campaigns", fields="id,name,effective_status", limit=100) if c["name"] == AD]
reklamlar = get_all(f"{AD_ACCOUNT}/ads", fields="id,name,creative,effective_status", limit=300)
print("Reklam adları:", sorted({a["name"] for a in reklamlar}))
kreatif = {}
for k in KAYNAK:
    aday = [a for a in reklamlar if a["name"].split("|")[0].strip() == k]
    aday.sort(key=lambda a: ("basla" not in a["name"], "form" in a["name"], "sayfa" in a["name"]))
    if aday:
        kreatif[k] = aday[0]["creative"]["id"]
print("Kreatifler:", {k: ("var" if v else "yok") for k, v in kreatif.items()}, "| eksik:", [k for k in KAYNAK if k not in kreatif])
print("Mevcut kampanya:", [(c["id"], c["effective_status"]) for c in mevcut] or "yok")

if KURU:
    print("KURU: kurulum yapılmadı")
elif mevcut:
    print("Kampanya zaten var, yeniden kurulmadı")
    if os.environ.get("AKTIFLESTIR") == "1":
        c = mevcut[0]["id"]
        for a in get_all(f"{c}/ads", fields="id,name"):
            post(a["id"], status="ACTIVE")
        for s_ in get_all(f"{c}/adsets", fields="id"):
            post(s_["id"], status="ACTIVE")
        post(c, status="ACTIVE")
        print("YAYINA ALINDI:", [(x["name"], x["effective_status"]) for x in
                                get_all(f"{c}/ads", fields="name,effective_status")])
else:
    camp = post(f"{AD_ACCOUNT}/campaigns", name=AD, objective="OUTCOME_TRAFFIC", special_ad_categories=[],
                status="PAUSED", buying_type="AUCTION", lifetime_budget=BUTCE * 100,
                bid_strategy="LOWEST_COST_WITHOUT_CAP")["id"]
    adset = post(f"{AD_ACCOUNT}/adsets", name="Anaokulu ve kreş karar vericileri | TR 28-62 | IG", campaign_id=camp,
                 billing_event="IMPRESSIONS", optimization_goal="LANDING_PAGE_VIEWS", destination_type="WEBSITE",
                 targeting=HEDEF, status="PAUSED", end_time=BITIS)["id"]
    for k, cid in kreatif.items():
        post(f"{AD_ACCOUNT}/ads", name=f"{k} | karar", adset_id=adset, creative={"creative_id": cid}, status="PAUSED")
    print(f"KURULDU (DURAKLATILMIŞ): kampanya {camp}, set {adset}, {len(kreatif)} reklam, bütçe {BUTCE} TL, bitiş {BITIS}")

# Konum: il kırılımı (toplu, kişisel veri yok) ve isteğe bağlı yalnızca "Türkiye'de yaşayanlar"
if mevcut:
    c = mevcut[0]["id"]
    il = get(f"{c}/insights", date_preset="maximum", breakdowns="region", fields="impressions,inline_link_clicks").get("data", [])
    print("İl kırılımı (gösterim, tık):", sorted([(r.get("region"), int(r.get("impressions", 0)), int(r.get("inline_link_clicks", 0))) for r in il], key=lambda x: -x[1]))
    if os.environ.get("YALNIZ_YASAYAN") == "1":
        for s_ in get_all(f"{c}/adsets", fields="id,targeting"):
            t = s_["targeting"]
            t["geo_locations"] = {"countries": ["TR"], "location_types": ["home"]}
            try:
                post(s_["id"], targeting=t)
                print("Konum güncellendi: yalnızca Türkiye'de yaşayanlar")
            except Exception as e:
                print("Konum güncellenemedi:", str(e)[:200])
        print("Yeni konum:", [s_["targeting"].get("geo_locations") for s_ in get_all(f"{c}/adsets", fields="targeting")])
