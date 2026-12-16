"""Salt okuma: hesaptaki bütün reklamların tüm zamanlar sonucu, kreatife göre toplanmış.
Ek adlar (| sayfa, | basla, | form) aynı kreatif sayılır. Kişisel veri yazmaz."""
import re
from collections import defaultdict
from meta import AD_ACCOUNT, get_all

ROWS = get_all(f"{AD_ACCOUNT}/insights", level="ad", date_preset="maximum", limit=200,
               fields="ad_name,campaign_name,spend,impressions,inline_link_clicks,actions")
T = defaultdict(lambda: defaultdict(float))
for r in ROWS:
    base = re.split(r"\s*\|\s*", r.get("ad_name", "?"))[0].strip()
    t = T[base]
    t["spend"] += float(r.get("spend", 0))
    t["imp"] += float(r.get("impressions", 0))
    t["click"] += float(r.get("inline_link_clicks", 0))
    for a in r.get("actions", []):
        k = a["action_type"]
        if k == "landing_page_view":
            t["lpv"] += float(a["value"])
        elif k in ("lead", "onsite_conversion.lead_grouped"):
            t["lead"] = max(t["lead"], 0) + (float(a["value"]) if k == "lead" else 0)
        elif k == "offsite_conversion.fb_pixel_complete_registration":
            t["reg"] += float(a["value"])
        elif k == "video_view":
            t["video"] += float(a["value"])

print("kreatif | harcama TL | gösterim | link tık | site ziyareti | form | deneme kaydı | ziyaret başı TL | form başı TL")
for k, t in sorted(T.items(), key=lambda kv: -kv[1]["spend"]):
    lpv = t["lpv"]; lead = t["lead"]
    print(f"{k} | {t['spend']:.0f} | {t['imp']:.0f} | {t['click']:.0f} | {lpv:.0f} | {lead:.0f} | {t['reg']:.0f} | "
          f"{(t['spend']/lpv) if lpv else 0:.2f} | {(t['spend']/lead) if lead else 0:.0f}")
print("TOPLAM harcama", round(sum(t["spend"] for t in T.values())))
