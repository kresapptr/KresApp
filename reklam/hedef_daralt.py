"""Velileri dışarıda bırakır (Mustafa, 14 Aralık: "velileri hedeflemesin, sadece yönetici çalışan").
- Yönetici ve form setleri: (anaokulu/kreş ilgi alanı) VE (okul öncesi iş unvanı YA DA Eğitim sektörü).
- Ebeveyn (aile durumu) hedeflemesi kaldırılır.
KURU=1 yalnızca tahmini kitleyi yazar. Kişisel veri yok."""
import copy, json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
import izle
from meta import AD_ACCOUNT, get, get_all, post

KURU = os.environ.get("KURU", "1") == "1"
setler = []
for ad in (izle.CAMPAIGN_NAME, izle.FORM_CAMP):
    c = izle.kampanya(ad)
    setler += get_all(f"{c['id']}/adsets", fields="id,name,effective_status,targeting")

form = next(s for s in setler if "anında form" in s["name"])
yon = next(s for s in setler if "yönetici ve kurucu" in s["name"])
fs = {k: v for g in form["targeting"]["flexible_spec"] for k, v in g.items()}
ILGI = {k: v for g in yon["targeting"]["flexible_spec"] for k, v in g.items()}["interests"]
IS = {"work_positions": fs["work_positions"], "industries": fs["industries"]}
EBEVEYN = fs["family_statuses"]


def tahmin(t):
    try:
        r = get(f"{AD_ACCOUNT}/reachestimate", targeting_spec=t).get("data", {})
        return f"{r.get('users_lower_bound', '?')} - {r.get('users_upper_bound', '?')}"
    except Exception as e:
        return f"tahmin alınamadı ({str(e)[:80]})"


# Meta detaylı hedefleme hariç tutmasını artık kabul etmiyor (code 100/3858492); veliler VE koşuluyla elenir.
for s in (yon, form):
    t = copy.deepcopy(s["targeting"])
    t["flexible_spec"] = [{"interests": ILGI}, IS]
    t.pop("exclusions", None)
    print(f"\n-- {s['name']} | {s['effective_status']}")
    print("  önce :", tahmin(s["targeting"]))
    print("  sonra:", tahmin(t))
    if not KURU:
        post(s["id"], targeting=t)
        print("  UYGULANDI")
print("\nKURU (değişiklik yok)" if KURU else "\nTamam")
