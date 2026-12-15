"""Salt okuma: devlet/özel okul öncesi yöneticileri için meslek, işyeri, ilgi seçenekleri."""
from meta import get, MetaError
def s(label, **p):
    try:
        d = get("search", **p).get("data", [])
    except MetaError as e:
        print(label, "HATA", e); return
    for r in d:
        print(f"{label} | {r.get('id')} | {r.get('name')} | {r.get('audience_size_upper_bound','')}")
for q in ["Okul Müdürü", "School Principal", "Principal", "Müdür Yardımcısı", "Vice Principal", "Anaokulu Müdürü",
          "Kindergarten teacher", "Anasınıfı öğretmeni", "Okul öncesi öğretmeni", "Preschool", "Kurucu", "Founder", "Okul Müdiresi", "Headteacher"]:
    s("meslek:" + q, type="adworkposition", q=q, limit=8)
for q in ["Milli Eğitim Bakanlığı", "MEB", "Anaokulu", "Kreş", "İlkokulu"]:
    s("isyeri:" + q, type="adworkemployer", q=q, limit=8)
for q in ["Milli Eğitim Bakanlığı", "Okul yönetimi", "School administration", "Eğitim yönetimi", "Educational leadership"]:
    s("ilgi:" + q, type="adinterest", q=q, locale="tr_TR", limit=6)
