"""Salt okuma: /basla öncesi (2-9 Aralık 18:00) ve sonrası (9-16 Aralık) karşılaştırma. Kişisel veri yazmaz."""
import json, time, calendar
from meta import get, get_all
ACT = "act_3043099432729872"; PIXEL = "1673143057494621"
CUT = calendar.timegm((2026, 12, 9, 15, 0, 0)); now = int(time.time())
def pix(a, b):
    tot = {}
    for row in get(f"{PIXEL}/stats", aggregation="event", start_time=a, end_time=b).get("data", []):
        for d in row.get("data", []):
            tot[d["value"]] = tot.get(d["value"], 0) + int(d.get("count", 0))
    return tot
def ins(since, until):
    r = get(f"{ACT}/insights", level="account", time_range=json.dumps({"since": since, "until": until}),
            fields="spend,impressions,clicks,actions").get("data", [])
    if not r: return {}
    a = {x["action_type"]: x["value"] for x in r[0].get("actions", [])}
    return {"harcama": r[0].get("spend"), "gösterim": r[0].get("impressions"), "tık": r[0].get("clicks"),
            "LPV": a.get("landing_page_view"), "lead": a.get("lead"), "kayıt": a.get("offsite_conversion.fb_pixel_complete_registration")}
print("ÖNCE  reklam:", ins("2026-12-02", "2026-12-09"))
print("SONRA reklam:", ins("2026-12-10", "2026-12-16"))
print("ÖNCE  pixel:", pix(CUT - 7 * 86400, CUT))
print("SONRA pixel:", pix(CUT, now))
