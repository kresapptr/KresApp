"""Salt okuma: kampanya sonuçlarını reklam, set, yaş/cinsiyet, il ve yerleşime göre döker."""
from meta import AD_ACCOUNT, CAMPAIGN_NAME, get, get_all

F = "spend,impressions,reach,frequency,clicks,inline_link_clicks,cpc,ctr,actions,cost_per_action_type"
KEYS = ("landing_page_view", "link_click", "offsite_conversion.fb_pixel_complete_registration",
        "complete_registration", "video_view", "post_engagement")


def act(r, kind="actions"):
    return {a["action_type"]: a["value"] for a in r.get(kind, []) if a["action_type"] in KEYS}


def dump(title, rows, label):
    print(f"\n== {title}")
    for r in rows:
        print(f"{label(r)} | {r.get('spend')} TL | gösterim {r.get('impressions')} | erişim {r.get('reach')} | "
              f"frek {r.get('frequency','-')[:4]} | link {r.get('inline_link_clicks')} | ctr {r.get('ctr','')[:4]} | "
              f"{act(r)} | maliyet {act(r,'cost_per_action_type')}")


c = [x for x in get_all(f"{AD_ACCOUNT}/campaigns", fields="id,name,effective_status,lifetime_budget,objective")
     if x["name"] == CAMPAIGN_NAME][0]
print(c)
q = dict(fields=F, date_preset="maximum")
dump("Kampanya", get(f"{c['id']}/insights", **q).get("data", []), lambda r: "toplam")
dump("Setler", get(f"{c['id']}/insights", level="adset", fields=F+",adset_name", date_preset="maximum").get("data", []), lambda r: r.get("adset_name", "?"))
qa = dict(q); qa["fields"] = F + ",ad_name,adset_name"
dump("Reklamlar", get(f"{c['id']}/insights", level="ad", limit=100, **qa).get("data", []),
     lambda r: f"{r.get('ad_name')} [{r.get('adset_name','')[:20]}]")
for bd in ("age,gender", "region", "publisher_platform,platform_position"):
    dump(f"Kırılım {bd}", get(f"{c['id']}/insights", breakdowns=bd, limit=200, **q).get("data", []),
         lambda r, bd=bd: " / ".join(str(r.get(k)) for k in bd.split(",")))
for a in get_all(f"{c['id']}/ads", fields="name,effective_status"):
    print("reklam", a["name"], a["effective_status"])
try:
    print("\nPixel olayları:", get("1673143057494621/stats", aggregation="event").get("data", [])[:20])
except Exception as e:
    print("pixel stats okunamadı:", e)
try:
    print("Özel kitleler:", get_all(f"{AD_ACCOUNT}/customaudiences", fields="id,name,approximate_count_lower_bound,subtype"))
except Exception as e:
    print("kitleler okunamadı:", e)
