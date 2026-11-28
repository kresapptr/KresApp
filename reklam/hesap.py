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
try:
    tx = get(f"{AD_ACCOUNT}/transactions", fields="time,amount,status,billing_reason,charge_type").get("data", [])
    print("ODEMELER:", json.dumps(tx, ensure_ascii=False))
except MetaError as e:
    print("ODEMELER okunamadi:", e)
