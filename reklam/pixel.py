"""Meta Pixel: kres.app için reklam hesabında Pixel kur ve durumunu raporla.

ISLEM=kur      -> "KresApp Site" adlı Pixel yoksa oluşturur, kimliğini yazar.
ISLEM=kontrol  -> Pixel'in son tetiklenme zamanını ve son 24 saatteki olay sayılarını yazar.
"""
import os, sys, time, json
sys.path.insert(0, os.path.dirname(__file__))
from meta import AD_ACCOUNT, get, post, get_all, MetaError

PIXEL_NAME = "KresApp Site"
islem = os.environ.get("ISLEM", "kontrol")


def bul():
    for p in get_all(f"{AD_ACCOUNT}/adspixels", fields="id,name,last_fired_time,creation_time"):
        if p.get("name") == PIXEL_NAME:
            return p
    return None


p = bul()
if islem == "kur" and not p:
    pid = post(f"{AD_ACCOUNT}/adspixels", name=PIXEL_NAME)["id"]
    print(f"Pixel oluşturuldu: {pid}")
    p = bul() or {"id": pid}
if not p:
    print("Pixel bulunamadı. Önce ISLEM=kur ile çalıştırın.")
    sys.exit(1)

print(f"PIXEL_ID={p['id']}")
print(f"Ad: {p.get('name')}  oluşturulma: {p.get('creation_time')}  son tetiklenme: {p.get('last_fired_time')}")
try:
    st = get(f"{p['id']}/stats", aggregation="event", start_time=int(time.time()) - 86400)
    toplam = {}
    for row in st.get("data", []):
        for d in row.get("data", []):
            toplam[d.get("value")] = toplam.get(d.get("value"), 0) + int(d.get("count", 0))
    print("Son 24 saat olaylar:", json.dumps(toplam, ensure_ascii=False))
except MetaError as e:
    print("İstatistik alınamadı:", e)
