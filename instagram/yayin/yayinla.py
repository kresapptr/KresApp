"""Instagram'a doğrudan Graph API ile yayın (Metricool yerine).

kuyruk.json: [{"id","zaman":"2027-01-01T10:00" (Europe/Istanbul),"tur":"POST|REEL|STORY",
               "medya":["instagram/post-08/a.jpg",...],"kapak":"...jpg","metin":"..."}]
Zamanı gelmiş ve yayinlandi.json'da olmayan öğeleri yayınlar. 12 saatten eski öğe atlanır.

Aynı paylaşımın iki kez çıkmaması için (10 Aralık 2026'da üç kopya çıktı) üç önlem:
1. Durum dosyaları (yayinlandi.json, hatalar.json) GitHub'dan API ile okunur ve oraya yazılır,
   çalışma kopyasındaki dosyaya ve git commit'e güvenilmez. Okunamazsa hiçbir şey yayınlanmaz.
2. Yayından ÖNCE öğe "yayınlanıyor" diye kaydedilir (sha ile, yarış olursa kaybeden vazgeçer).
3. Gönderi ve Reels için Instagram'da aynı açıklamayla son paylaşım var mı diye bakılır.
Kullanım: yayinla.py            zamanı gelenleri yayınla
          yayinla.py --kuru     yalnızca ne yayınlanacağını yaz
          yayinla.py --deneme   durum kaydının GitHub'a yazılabildiğini sına
"""
import base64, json, os, sys, time, urllib.error, urllib.request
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
REPO = os.environ.get("GITHUB_REPOSITORY", "")
GH_TOKEN = os.environ.get("GITHUB_TOKEN", "")
UZAK = bool(REPO and GH_TOKEN and os.environ.get("GITHUB_ACTIONS"))
BAYAT = timedelta(minutes=20)  # bu kadar süredir "yayınlanıyor" kalan kayıt yarım kalmış sayılır


class DurumHatasi(Exception):
    pass


def _gh(method, yol, govde=None):
    req = urllib.request.Request(
        f"https://api.github.com/repos/{REPO}/contents/{yol}" + ("?ref=main" if method == "GET" else ""),
        data=json.dumps(govde).encode() if govde else None, method=method,
        headers={"Authorization": f"Bearer {GH_TOKEN}", "Accept": "application/vnd.github+json", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode())


def durum_oku(dosya, varsayilan):
    """(içerik, sha). Actions içinde GitHub'daki güncel hâli okur; okunamazsa DurumHatasi."""
    if not UZAK:
        return (json.load(open(dosya, encoding="utf-8")) if os.path.exists(dosya) else varsayilan), None
    yol = "instagram/yayin/" + os.path.basename(dosya)
    for deneme in range(3):
        try:
            r = _gh("GET", yol)
            return json.loads(base64.b64decode(r["content"]).decode("utf-8")), r["sha"]
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return varsayilan, None
            son = e
        except Exception as e:
            son = e
        time.sleep(5)
    raise DurumHatasi(f"{yol} okunamadı: {son}")


def durum_yaz(dosya, veri, sha, mesaj):
    """Yazar, yeni sha'yı döndürür. Başkası araya girdiyse (409/422) DurumHatasi."""
    json.dump(veri, open(dosya, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if not UZAK:
        return None
    yol = "instagram/yayin/" + os.path.basename(dosya)
    govde = {"message": mesaj, "branch": "main",
             "content": base64.b64encode(json.dumps(veri, ensure_ascii=False, indent=1).encode("utf-8")).decode()}
    if sha:
        govde["sha"] = sha
    try:
        return _gh("PUT", yol, govde)["content"]["sha"]
    except Exception as e:
        raise DurumHatasi(f"{yol} yazılamadı: {e}")


def instagramda_var(o, sonra):
    """Bu öğe Instagram'da zaten çıkmış mı? Çıkmışsa medya kimliği."""
    def t(x):
        return datetime.fromisoformat(x["timestamp"].replace("+0000", "+00:00"))
    if o["tur"] == "STORY":
        for h in get(f"{IG_USER_ID}/stories", fields="id,timestamp").get("data", []):
            if t(h) >= sonra:
                return h["id"]
        return None
    metin = (o.get("metin") or "").strip()
    for m in get(f"{IG_USER_ID}/media", fields="id,caption,timestamp", limit=25).get("data", []):
        if metin and (m.get("caption") or "").strip() == metin and t(m) >= sonra - timedelta(hours=36):
            return m["id"]
    return None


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


def durum_denemesi():
    """Durum kaydı GitHub'a yazılabiliyor mu ve eski sha reddediliyor mu?"""
    b, sha = durum_oku(BITEN, {})
    yeni = durum_yaz(BITEN, b, sha, "Instagram: durum kaydı denemesi")
    print("okundu:", len(b), "kayıt; yazıldı:", yeni)
    try:
        durum_yaz(BITEN, b, "0" * 40, "eski sha")
        print("HATA: eski sha kabul edildi")
        sys.exit(3)
    except DurumHatasi:
        print("eski sha reddedildi (beklenen)")
    print("hatalar:", len(durum_oku(HATA, {"hatalar": []})[0].get("hatalar", [])))


def main():
    if "--deneme" in sys.argv:
        return durum_denemesi()
    kuru = "--kuru" in sys.argv
    kuyruk = json.load(open(KUYRUK, encoding="utf-8"))
    biten, sha = durum_oku(BITEN, {})
    simdi = datetime.now(TZ)
    hata = 0
    for o in kuyruk:
        if o["id"] in biten and biten[o["id"]].get("medya_id"):
            continue
        z = datetime.fromisoformat(o["zaman"]).replace(tzinfo=TZ)
        if z > simdi:
            continue
        if simdi - z > timedelta(hours=12):
            print("atlandı (12 saatten eski):", o["id"])
            continue
        # Dakikada bir çalıştığı için: aynı öğe 3 kez hata verdiyse o gün yeniden deneme.
        onceki = durum_oku(HATA, {"hatalar": []})[0].get("hatalar", [])
        if sum(1 for h in onceki if h["id"] == o["id"]) >= 3:
            continue
        if kuru:
            print("yayınlanacak:", o["id"], o["tur"], o["zaman"])
            continue
        try:
            yarim = biten.get(o["id"])
            if yarim:  # "yayınlanıyor" kaydı var: başka bir çalışma üstünde ya da yarım kalmış
                basla = datetime.fromisoformat(yarim["basladi"])
                if simdi - basla < BAYAT:
                    print("başka bir çalışma yayınlıyor, atlandı:", o["id"])
                    continue
                var = instagramda_var(o, basla - timedelta(minutes=1))
                if var:
                    biten[o["id"]] = {"medya_id": var, "zaman": yarim["basladi"]}
                    sha = durum_yaz(BITEN, biten, sha, f"Instagram: {o['id']} zaten yayında, kaydedildi")
                    print("zaten yayında (yarım kalan kayıt tamamlandı):", o["id"], var)
                    continue
            elif o["tur"] != "STORY":
                var = instagramda_var(o, z)
                if var:
                    biten[o["id"]] = {"medya_id": var, "zaman": simdi.isoformat(timespec="seconds")}
                    sha = durum_yaz(BITEN, biten, sha, f"Instagram: {o['id']} zaten yayında, kaydedildi")
                    print("zaten yayında, yeniden yayınlanmadı:", o["id"], var)
                    continue
            # Yayından önce yer ayır. Yazılamazsa (başkası araya girdi, GitHub yanıt vermedi) yayınlama.
            biten[o["id"]] = {"basladi": simdi.isoformat(timespec="seconds")}
            sha = durum_yaz(BITEN, biten, sha, f"Instagram: {o['id']} yayınlanıyor")
        except DurumHatasi as e:
            print("DURUM KAYDI YAZILAMADI, yayın yapılmadı:", o["id"], e)
            sys.exit(3)
        except MetaError as e:
            print("Instagram'a bakılamadı, bu turda yayın yapılmadı:", o["id"], e)
            continue
        print("yayınlanıyor:", o["id"], o["tur"], o["zaman"], flush=True)
        try:
            cid = kapsayici(o)
            bekle(cid)
            mid = post(f"{IG_USER_ID}/media_publish", creation_id=cid)["id"]
            biten[o["id"]] = {"medya_id": mid, "zaman": simdi.isoformat(timespec="seconds")}
            print("yayınlandı:", o["id"], mid, flush=True)
            for deneme in range(5):
                try:
                    sha = durum_yaz(BITEN, biten, durum_oku(BITEN, {})[1] if deneme else sha, f"Instagram: {o['id']} yayınlandı")
                    break
                except DurumHatasi as e:
                    print("kayıt yazılamadı, yeniden denenecek:", e, flush=True)
                    time.sleep(15)
            else:
                # Kayıt "yayınlanıyor" olarak kaldı; sonraki çalışma Instagram'a bakıp tamamlar, yeniden yayınlamaz.
                print("KAYIT YAZILAMADI, çalışma durduruluyor:", o["id"])
                sys.exit(3)
        except MetaError as e:
            hata += 1
            print("HATA:", o["id"], e)
            # Tek tek e-posta atılmaz: hata sabah e-postasının Instagram bölümünde görünür.
            # Ayrı e-posta yalnızca acil durumda (jeton geçersiz / izin yok), günde en çok bir kez.
            # Yer ayırma kaydını geri al ki sonraki denemede yeniden yayınlanabilsin.
            try:
                biten.pop(o["id"], None)
                sha = durum_yaz(BITEN, biten, sha, f"Instagram: {o['id']} yayınlanamadı")
                kayit, hsha = durum_oku(HATA, {"hatalar": []})
            except DurumHatasi as e3:
                print("durum kaydı güncellenemedi:", e3)
                sys.exit(3)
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
            try:
                durum_yaz(HATA, kayit, hsha, f"Instagram: {o['id']} hata kaydı")
            except DurumHatasi as e3:
                print("hata kaydı yazılamadı:", e3)
    sys.exit(1 if hata else 0)


if __name__ == "__main__":
    try:
        main()
    except DurumHatasi as e:
        print("DURUM OKUNAMADI, yayın yapılmadı:", e)
        sys.exit(3)
