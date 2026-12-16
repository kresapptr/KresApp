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

unvan = {}
for q in UNVAN_ARA:
    for r in ara(type="adworkposition", q=q, limit=10):
        ad = r.get("name", "")
        isaret = any(k in ad.lower() for k in KARAR) and "öğretmen" not in ad.lower() and "teacher" not in ad.lower()
        print(f"unvan:{q} | {r.get('id')} | {ad} | {r.get('audience_size_upper_bound','')} | {'SEÇ' if isaret else '-'}")
        if isaret:
            unvan[r["id"]] = ad
print("\nSEÇİLEN UNVANLAR:", list(unvan.values()))

taban = {"geo_locations": {"countries": ["TR"], "location_types": ["home", "recent"]}, "age_min": 28, "age_max": 62,
         "targeting_automation": {"advantage_audience": 0}}
I = {"interests": [{"id": k, "name": v} for k, v in ilgi.items()]}
U = {"work_positions": [{"id": k, "name": v} for k, v in unvan.items()]}
E = {"industries": [{"id": "6012", "name": "Education and Libraries"}]}
YON = ("Business page admins", "Instagram Business Profile Admins")
B = {"behaviors": [{"id": r["id"], "name": r["name"]} for r in ara(type="adTargetingCategory", **{"class": "behaviors"}, locale="en_US", limit=500)
                   if r.get("name") in YON]}
print("DAVRANIŞ:", [b["name"] for b in B["behaviors"]])
for ad, fs in [("A: ilgi VE karar verici unvan", [I, U]),
               ("B: ilgi VE unvan VE eğitim sektörü", [I, U, E]),
               ("C: ilgi VE işletme sayfası/IG işletme yöneticisi", [I, B]),
               ("D: ilgi VE (unvan YA DA sayfa yöneticisi)", [I, {**U, **B}])]:
    print(f"{ad}: {tahmin({**taban, 'flexible_spec': fs})}")
