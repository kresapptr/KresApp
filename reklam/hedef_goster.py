"""Salt okuma: iki kampanyadaki reklam setlerinin hedeflemesini yazar (kişisel veri yok)."""
import json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
import izle
from meta import get_all

for ad in (izle.KARAR_CAMP, izle.CAMPAIGN_NAME, izle.FORM_CAMP):
    c = izle.kampanya(ad)
    print(f"\n==== {ad}")
    for s in get_all(f"{c['id']}/adsets", fields="name,effective_status,targeting"):
        t = s.get("targeting", {})
        print(f"\n-- {s['name']} | {s['effective_status']}")
        print("  yaş:", t.get("age_min"), "-", t.get("age_max"), "| cinsiyet:", t.get("genders", "hepsi"))
        print("  konum:", json.dumps(t.get("geo_locations", {}), ensure_ascii=False)[:200])
        print("  özel kitle:", [a.get("name") for a in t.get("custom_audiences", [])])
        for grup in t.get("flexible_spec", []):
            for k, v in grup.items():
                print(f"  DAHİL {k}:", [x.get("name") for x in v] if isinstance(v, list) else v)
        for k, v in (t.get("exclusions") or {}).items():
            print(f"  HARİÇ {k}:", [x.get("name") for x in v] if isinstance(v, list) else v)
        for k in ("interests", "work_positions", "family_statuses", "behaviors", "industries", "life_events"):
            if t.get(k):
                print(f"  {k}:", [x.get("name") for x in t[k]])
        print("  advantage audience:", (t.get("targeting_automation") or {}).get("advantage_audience"))

from meta import get as _get
_k = izle.kampanya(izle.KARAR_CAMP)
if _k:
    print("\nKarar vericiler ülke kırılımı:", [(r.get("country"), r.get("impressions")) for r in
          _get(f"{_k['id']}/insights", date_preset="maximum", breakdowns="country", fields="impressions").get("data", [])])

# Kimlere ulaştı: toplu kırılım (kişisel veri yok). Daraltma 14 Aralık'ta yapıldı.
from meta import get
c = izle.kampanya(izle.CAMPAIGN_NAME)
for s in get_all(f"{c['id']}/adsets", fields="id,name,effective_status"):
    if s["effective_status"] != "ACTIVE":
        continue
    for etiket, q in (("14 Aralık'tan beri", {"time_range": json.dumps({"since": "2026-12-14", "until": "2026-12-15"})}),
                      ("tüm zaman", {"date_preset": "maximum"})):
        for bd in ("age", "gender", "region"):
            rows = get(f"{s['id']}/insights", breakdowns=bd, fields="impressions,reach,inline_link_clicks,spend",
                       limit=100, **q).get("data", [])
            rows.sort(key=lambda r: -int(r.get("impressions", 0)))
            top = ", ".join(f"{r.get(bd)}: {r.get('impressions')} gös/{r.get('inline_link_clicks', 0)} tık/{float(r.get('spend', 0)):.0f}TL"
                            for r in rows[:8])
            print(f"KIRILIM | {s['name'][:40]} | {etiket} | {bd} | {top}")
