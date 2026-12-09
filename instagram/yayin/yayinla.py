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
HATA = os.path.join(D, "hatalar.json")
ACIL_KOD = ("(code 190/", "(code 10/", "(code 200/")  # jeton geçersiz ya da izin yok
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
        # Dakikada bir çalıştığı için: aynı öğe 3 kez hata verdiyse o gün yeniden deneme.
        if os.path.exists(HATA):
            onceki = json.load(open(HATA, encoding="utf-8")).get("hatalar", [])
            if sum(1 for h in onceki if h["id"] == o["id"]) >= 3:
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
            # Tek tek e-posta atılmaz: hata sabah e-postasının Instagram bölümünde görünür.
            # Ayrı e-posta yalnızca acil durumda (jeton geçersiz / izin yok), günde en çok bir kez.
            kayit = json.load(open(HATA, encoding="utf-8")) if os.path.exists(HATA) else {"hatalar": []}
            kayit["hatalar"] = kayit["hatalar"][-50:] + [{"id": o["id"], "zaman": simdi.isoformat(timespec="seconds"), "hata": str(e)[:300]}]
            gun = simdi.strftime("%Y-%m-%d")
            if any(k in str(e) for k in ACIL_KOD) and kayit.get("acil") != gun:
                kayit["acil"] = gun
                try:
                    import mailer
                    mailer.acil(
                        "Instagram paylaşımları durdu",
                        "Planlanan gönderiler Instagram'a yayınlanamıyor; Meta bağlantı izni geçersiz görünüyor.",
                        [("Meta İşletme ayarlarında “kresapp-bot” için yeni bir erişim anahtarı oluşturun.",
                          "https://business.facebook.com/settings/system-users", "İşletme ayarlarını aç"),
                         "Proje sohbetinden bize haber verin; anahtarı yerine koyup bekleyen paylaşımları yeniden yayınlayalım."],
                        "Günlük görsel, Story ve Reels paylaşımları. Bekleyenler kaybolmaz, düzelince yayınlanır.",
                        f"https://github.com/kresapptr/KresApp/actions/runs/{os.environ.get('GITHUB_RUN_ID', '')}")
                except Exception as e2:
                    print("e-posta gönderilemedi:", e2)
            json.dump(kayit, open(HATA, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    sys.exit(1 if hata else 0)


if __name__ == "__main__":
    main()
