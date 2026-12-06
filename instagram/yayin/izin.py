"""Jetonun Instagram'a içerik yayınlama izni var mı, yalnızca okur."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "reklam"))
from meta import get, IG_USER_ID, MetaError
try:
    p = get("me/permissions")
    print("izinler:", sorted(x["permission"] for x in p.get("data", []) if x.get("status") == "granted"))
except MetaError as e:
    print("izin okunamadı:", e)
try:
    print("hesap:", get(IG_USER_ID, fields="username,media_count"))
    print("yayın kotası:", get(f"{IG_USER_ID}/content_publishing_limit", fields="quota_usage,config"))
except MetaError as e:
    print("hata:", e)
