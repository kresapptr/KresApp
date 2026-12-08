"""Instagram'a doğrudan Graph API ile yayın (Metricool yerine).

kuyruk.json: [{"id","zaman":"2027-01-01T10:00" (Europe/Istanbul),"tur":"POST|REEL|STORY",
               "medya":["instagram/post-08/a.jpg",...],"kapak":"...jpg","metin":"..."}]
Zamanı gelmiş ve yayinlandi.json'da olmayan öğeleri yayınlar. 12 saatten eski öğe atlanır.
Kullanım: yayinla.py            zamanı gelenleri yayınla
          yayinla.py --kuru     yalnızca ne yayınlanacağını yaz
"""
import json, os, sys, time
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

D = os.path.dirname(__file__)
sys.path.insert(0, os.path.join(D, "..", "..", "reklam"))
from meta import get, post, IG_USER_ID, MetaError

RAW = "https://raw.githubusercontent.com/kresapptr/KresApp/main/"
TZ = ZoneInfo("Europe/Istanbul")
KUYRUK = os.path.join(D, "kuyruk.json")
BITEN = os.path.join(D, "yayinlandi.json")
VIDEO = (".mp4", ".mov")


def url(p):
    return p if p.startswith("http") else RAW + p


def bekle(cid):
    for _ in range(60):
        s = get(cid, fields="status_code,status").get("status_code")
        if s == "FINISHED":
            return
        if s in ("ERROR", "EXPIRED"):
            raise MetaError(f"kapsayıcı {cid}: {get(cid, fields='status')}")
        time.sleep(10)
    raise MetaError(f"kapsayıcı {cid} hazır olmadı")


def kapsayici(o):
    tur, medya, metin = o["tur"], o["medya"], o.get("metin", "")
    ig = f"{IG_USER_ID}/media"
    if tur == "STORY":
        m = medya[0]
        k = "video_url" if m.lower().endswith(VIDEO) else "image_url"
        return post(ig, media_type="STORIES", **{k: url(m)})["id"]
    if tur == "REEL":
        p = dict(media_type="REELS", video_url=url(medya[0]), caption=metin, share_to_feed="true")
        if o.get("kapak"):
            p["cover_url"] = url(o["kapak"])
        return post(ig, **p)["id"]
    if len(medya) == 1:
        return post(ig, image_url=url(medya[0]), caption=metin)["id"]
    cocuk = []
    for m in medya:
        c = post(ig, image_url=url(m), is_carousel_item="true")["id"]
        bekle(c)
        cocuk.append(c)
    return post(ig, media_type="CAROUSEL", children=",".join(cocuk), caption=metin)["id"]


def main():
    kuru = "--kuru" in sys.argv
    kuyruk = json.load(open(KUYRUK, encoding="utf-8"))
    biten = json.load(open(BITEN, encoding="utf-8")) if os.path.exists(BITEN) else {}
    simdi = datetime.now(TZ)
    hata = 0
    for o in kuyruk:
        if o["id"] in biten:
            continue
        z = datetime.fromisoformat(o["zaman"]).replace(tzinfo=TZ)
        if z > simdi:
            continue
        if simdi - z > timedelta(hours=12):
            print("atlandı (12 saatten eski):", o["id"])
            continue
        print("yayınlanıyor:", o["id"], o["tur"], o["zaman"], flush=True)
        if kuru:
            continue
        try:
            cid = kapsayici(o)
            bekle(cid)
            mid = post(f"{IG_USER_ID}/media_publish", creation_id=cid)["id"]
            biten[o["id"]] = {"medya_id": mid, "zaman": simdi.isoformat(timespec="seconds")}
            json.dump(biten, open(BITEN, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            print("yayınlandı:", o["id"], mid)
        except MetaError as e:
            hata += 1
            print("HATA:", o["id"], e)
            try:
                from mailer import send
                send("Instagram paylaşımı yayınlanamadı: " + o["id"], str(e))
            except Exception as e2:
                print("e-posta gönderilemedi:", e2)
    sys.exit(1 if hata else 0)


if __name__ == "__main__":
    main()
