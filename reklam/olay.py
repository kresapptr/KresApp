"""Sabah raporuna giden olay günlüğü.

Mustafa (8 Aralık): her değişiklik için ayrı e-posta atılmasın; hepsi 09:00 sabah mailinde
toplansın, ayrı e-posta yalnızca acil durumda gitsin.

Her olay `olaylar` dalına ayrı bir JSON dosyası olarak yazılır (aynı anda çalışan işler
birbirini ezmesin diye). Sabah raporu (izle.py) son 24 saatin olaylarını okur.

Başka bir iş (ör. Instagram paylaşımları) de olay ekleyebilir:
    python3 reklam/olay.py instagram "Bugün paylaşıldı: ..." "isteğe bağlı ayrıntı"
Kategoriler: reklam, butce, instagram, uyari, hata. İş akışında GITHUB_TOKEN env'i ve
`permissions: contents: write` gerekir.
"""
import base64, datetime as dt, json, os, random, sys, urllib.request, urllib.error

REPO = os.environ.get("GITHUB_REPOSITORY", "kresapptr/KresApp")
DAL = "olaylar"
API = f"https://api.github.com/repos/{REPO}"


def _gh(method, path, data=None):
    tok = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if not tok:
        raise RuntimeError("GITHUB_TOKEN yok")
    req = urllib.request.Request(API + path, method=method,
                                 data=json.dumps(data).encode() if data is not None else None,
                                 headers={"Authorization": f"Bearer {tok}", "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode() or "null")


def _dal_hazirla():
    try:
        _gh("GET", f"/git/ref/heads/{DAL}")
    except urllib.error.HTTPError as e:
        if e.code != 404:
            raise
        sha = _gh("GET", "/git/ref/heads/main")["object"]["sha"]
        _gh("POST", "/git/refs", {"ref": f"refs/heads/{DAL}", "sha": sha})


def kaydet(kategori, baslik, ayrinti="", onem="bilgi", gereken=""):
    """Olayı kaydeder; kaydedemezse False döner (çağıran e-postaya düşebilir)."""
    now = dt.datetime.now(dt.timezone.utc)
    kayit = {"zaman": now.isoformat(), "kategori": kategori, "baslik": baslik, "ayrinti": ayrinti,
             "onem": onem, "gereken": gereken, "is": os.environ.get("GITHUB_WORKFLOW", "")}
    ad = f"olaylar/{now:%Y%m%dT%H%M%S}-{random.randrange(16**6):06x}.json"
    try:
        _dal_hazirla()
        _gh("PUT", f"/contents/{ad}", {"message": f"olay: {baslik[:60]}", "branch": DAL,
                                         "content": base64.b64encode(json.dumps(kayit, ensure_ascii=False).encode()).decode()})
        print("Olay kaydedildi (sabah raporunda):", baslik)
        return True
    except Exception as e:
        print("Olay kaydedilemedi:", e)
        return False


def son_olaylar(saat=24):
    """Son `saat` saatin olaylarını eskiden yeniye döndürür."""
    try:
        dosyalar = _gh("GET", f"/contents/olaylar?ref={DAL}")
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return []
        raise
    sinir = dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=saat)
    out = []
    for f in sorted(dosyalar, key=lambda x: x["name"]):
        try:
            t = dt.datetime.strptime(f["name"][:15], "%Y%m%dT%H%M%S").replace(tzinfo=dt.timezone.utc)
        except ValueError:
            continue
        if t < sinir:
            continue
        icerik = _gh("GET", f"/contents/{f['path']}?ref={DAL}")
        out.append(json.loads(base64.b64decode(icerik["content"]).decode()))
    return out


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit("kullanım: olay.py <kategori> <başlık> [ayrıntı] [önem]")
    ok = kaydet(sys.argv[1], sys.argv[2], *(sys.argv[3:5]))
    sys.exit(0 if ok else 1)
