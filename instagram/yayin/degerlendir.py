"""9-22 Aralık 2026 paylaşımlarının etkileşim özeti. Yalnızca okur, toplam sayıları yazar."""
import sys, os, json
from datetime import datetime, timezone
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "reklam"))
from meta import get, IG_USER_ID, MetaError

BAS = datetime(2026, 12, 8, 21, 0, tzinfo=timezone.utc)   # 9 Aralık 00:00 İstanbul
SON = datetime(2026, 12, 22, 21, 0, tzinfo=timezone.utc)  # 23 Aralık 00:00 İstanbul
h = get(IG_USER_ID, fields="followers_count,media_count")
print("takipci:", h.get("followers_count"), "toplam paylasim:", h.get("media_count"))
ms = get(f"{IG_USER_ID}/media", fields="timestamp,media_product_type,media_type,like_count,comments_count", limit=100).get("data", [])
sec = []
for m in ms:
    t = datetime.fromisoformat(m["timestamp"].replace("+0000", "+00:00"))
    if BAS <= t < SON:
        sec.append(m)
b = sum(m.get("like_count", 0) or 0 for m in sec)
y = sum(m.get("comments_count", 0) or 0 for m in sec)
n = len(sec)
print(f"donem: {n} paylasim, {b} begeni, {y} yorum, paylasim basi {(b + y) / n if n else 0:.2f}")
for tur in ("FEED", "REELS"):
    s = [m for m in sec if m.get("media_product_type") == tur]
    if s:
        print(f"  {tur}: {len(s)} adet, {sum((m.get('like_count',0) or 0)+(m.get('comments_count',0) or 0) for m in s)} begeni+yorum")
for ad, kw in (("follower_count", dict(metric="follower_count", period="day")),
               ("follows_and_unfollows", dict(metric="follows_and_unfollows", period="day", metric_type="total_value", breakdown="follow_type")),
               ("reach", dict(metric="reach", period="day", metric_type="total_value"))):
    try:
        r = get(f"{IG_USER_ID}/insights", since=int(BAS.timestamp()), until=int(SON.timestamp()), **kw)
        print(ad + ":", json.dumps(r.get("data"), ensure_ascii=False)[:1500])
    except Exception as e:
        print(ad, "okunamadi:", str(e)[:200])
