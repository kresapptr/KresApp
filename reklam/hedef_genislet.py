"""15 Aralık (Mustafa: özel ve devlet anaokulu/kreşlere satılabilir).
- Yönetici seti ve form seti: (anaokulu/kreş ilgi alanı) VE (okul öncesi/okul yöneticisi unvanı YA DA
  MEB işyeri YA DA Eğitim sektörü). Devlet anaokulu ve ilkokul anasınıfı müdür/öğretmenleri de girsin.
- Yeniden hedefleme seti duraklatılır (Mustafa onayı: bütçe yöneticilere).
KURU=1 yalnızca tahmini yazar. Kişisel veri yok."""
import copy, os, sys
sys.path.insert(0, os.path.dirname(__file__))
import izle
from meta import AD_ACCOUNT, get, get_all, post

KURU = os.environ.get("KURU", "1") == "1"
EK_UNVAN = [("347155165478778", "Kindergarten Teacher"), ("805379809539672", "Pre-Kindergarten Teacher (Pre-K Teacher)"),
            ("1562586333979670", "Elementary School Principal"), ("1637754126444386", "K-12 School Principal"),
            ("106622896044549", "Vice-principal"), ("621597494652947", "Assistant Principal"),
            ("209969802464062", "Principal teacher"), ("197853656906759", "Kurucusu-Sahibi"),
            ("138050029568986", "Owner and Founder"), ("446739432142657", "Special Education Preschool Teacher")]
MEB = [("653189501388943", "Türkiye Cumhuriyeti Millî Eğitim Bakanlığı"), ("492239020816049", "MEB"),
       ("148387865190777", "meb de öğretmen")]


def tahmin(t):
    try:
        r = get(f"{AD_ACCOUNT}/reachestimate", targeting_spec=t).get("data", {})
        return f"{r.get('users_lower_bound', '?')} - {r.get('users_upper_bound', '?')}"
    except Exception as e:
        return f"tahmin alınamadı ({str(e)[:80]})"


def ekle(liste, ekler):
    ids = {x["id"] for x in liste}
    return liste + [{"id": i, "name": n} for i, n in ekler if i not in ids]


setler = []
for ad in (izle.CAMPAIGN_NAME, izle.FORM_CAMP):
    setler += get_all(f"{izle.kampanya(ad)['id']}/adsets", fields="id,name,effective_status,targeting")

for s in setler:
    if "yönetici ve kurucu" in s["name"] or "anında form" in s["name"]:
        t = copy.deepcopy(s["targeting"])
        g = {k: v for grup in t["flexible_spec"] for k, v in grup.items()}
        is_grubu = {"work_positions": ekle(g.get("work_positions", []), EK_UNVAN),
                    "work_employers": ekle(g.get("work_employers", []), MEB),
                    "industries": g.get("industries", [])}
        t["flexible_spec"] = [{"interests": g["interests"]}, is_grubu]
        print(f"\n-- {s['name']} | {s['effective_status']}\n  önce : {tahmin(s['targeting'])}\n  sonra: {tahmin(t)}")
        if not KURU:
            post(s["id"], targeting=t)
            print("  UYGULANDI")
    elif "Yeniden hedefleme" in s["name"] and s["effective_status"] == "ACTIVE":
        print(f"\n-- {s['name']}: duraklatılacak")
        if not KURU:
            post(s["id"], status="PAUSED")
            print("  DURAKLATILDI")
print("\nKURU (değişiklik yok)" if KURU else "\nTamam")
