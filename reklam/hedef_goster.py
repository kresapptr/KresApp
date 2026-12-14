"""Salt okuma: iki kampanyadaki reklam setlerinin hedeflemesini yazar (kişisel veri yok)."""
import json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
import izle
from meta import get_all

for ad in (izle.CAMPAIGN_NAME, izle.FORM_CAMP):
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
