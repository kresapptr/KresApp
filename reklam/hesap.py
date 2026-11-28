"""Reklam hesabının harcama/fatura durumunu yazdırır (salt okuma)."""
import json
from meta import AD_ACCOUNT, get, MetaError

acc = get(AD_ACCOUNT, fields="name,currency,account_status,amount_spent,balance,spend_cap,funding_source_details")
fs = acc.pop("funding_source_details", None) or {}
print("HESAP:", json.dumps(acc, ensure_ascii=False))
print("ODEME YONTEMI:", json.dumps({k: fs.get(k) for k in ("type", "display_string")}, ensure_ascii=False))
ins = get(f"{AD_ACCOUNT}/insights", date_preset="maximum", fields="spend,impressions,inline_link_clicks").get("data", [])
print("TOPLAM INSIGHTS:", json.dumps(ins, ensure_ascii=False))
for preset in ("today", "yesterday"):
    d = get(f"{AD_ACCOUNT}/insights", date_preset=preset, fields="spend").get("data", [])
    print(preset.upper(), json.dumps(d))
for ad in get(f"{AD_ACCOUNT}/ads", fields="name,effective_status,ad_review_feedback", limit=50).get("data", []):
    print("REKLAM:", json.dumps(ad, ensure_ascii=False))
