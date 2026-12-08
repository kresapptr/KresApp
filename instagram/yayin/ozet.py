"""Sabah e-postasının Instagram bölümü: son 24 saatte yayınlananlar, hatalar, bugünün planı, haberler."""
import json, os, sys
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

D = os.path.dirname(__file__)
sys.path.insert(0, os.path.join(D, "..", "..", "reklam"))
TZ = ZoneInfo("Europe/Istanbul")
TUR = {"POST": "görsel", "REEL": "Reels", "STORY": "Story"}


def _oku(ad, varsayilan):
    p = os.path.join(D, ad)
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else varsayilan


def instagram_bolumu():
    from meta import get, IG_USER_ID
    simdi = datetime.now(TZ)
    dun = simdi - timedelta(hours=24)
    kuyruk = _oku("kuyruk.json", [])
    biten = _oku("yayinlandi.json", {})
    hatalar = _oku("hatalar.json", {}).get("hatalar", [])
    haberler = _oku("haberler.json", [])
    tur = {o["id"]: o for o in kuyruk}
    out = ["", "INSTAGRAM"]
    for h in haberler:
        if h.get("tarih") == simdi.strftime("%Y-%m-%d"):
            out.append("Haber: " + h["metin"])
    yeni = [(k, v) for k, v in biten.items() if datetime.fromisoformat(v["zaman"]) >= dun]
    out.append(f"Son 24 saatte yayınlanan: {len(yeni)}")
    for k, v in yeni:
        o = tur.get(k, {})
        out.append(f"  - {v['zaman'][11:16]} {TUR.get(o.get('tur'), '')} {k}")
    hy = [h for h in hatalar if datetime.fromisoformat(h["zaman"]) >= dun]
    if hy:
        out.append(f"YAYINLANAMAYAN: {len(hy)}")
        for h in hy:
            out.append(f"  - {h['id']}: {h['hata'][:160]}")
    bugun = [o for o in kuyruk if o["zaman"][:10] == simdi.strftime("%Y-%m-%d")]
    out.append("Bugünün planı: " + (", ".join(f"{o['zaman'][11:16]} {TUR[o['tur']]}" for o in sorted(bugun, key=lambda x: x["zaman"])) or "boş"))
    try:
        h = get(IG_USER_ID, fields="followers_count,media_count")
        out.append(f"Takipçi: {h.get('followers_count')} | toplam paylaşım: {h.get('media_count')}")
        ms = get(f"{IG_USER_ID}/media", fields="timestamp,media_product_type,like_count,comments_count", limit=30).get("data", [])
        hafta = [m for m in ms if datetime.fromisoformat(m["timestamp"].replace("+0000", "+00:00")) >= simdi - timedelta(days=7)]
        if hafta:
            b = sum(m.get("like_count", 0) for m in hafta)
            y = sum(m.get("comments_count", 0) for m in hafta)
            out.append(f"Son 7 gün: {len(hafta)} paylaşım, {b} beğeni, {y} yorum (paylaşım başı {b / len(hafta):.1f} beğeni)")
    except Exception as e:
        out.append(f"Instagram sayıları okunamadı: {str(e)[:120]}")
    return out


if __name__ == "__main__":
    print("\n".join(instagram_bolumu()))
