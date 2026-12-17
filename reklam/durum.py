"""Salt okuma durum özeti (kişisel veri yazmaz; depo herkese açık, iş kayıtları da öyle)."""
import os, sys
os.environ["DENEME"] = "1"  # izle.py'de reklam duraklatma vb. yan etki olmasın
sys.path.insert(0, os.path.dirname(__file__))
import izle
from meta import get, get_all

F = "spend,impressions,reach,inline_link_clicks,actions"
for ad in (izle.KARAR_CAMP, izle.CAMPAIGN_NAME, izle.FORM_CAMP):
    c = izle.kampanya(ad)
    if not c:
        print("YOK:", ad); continue
    print(f"\n== {ad} | {c['effective_status']} | bütçe {int(c.get('lifetime_budget') or 0)/100:.0f}")
    for p in ("maximum", "yesterday", "today"):
        r = (get(f"{c['id']}/insights", date_preset=p, fields=F).get("data") or [{}])[0]
        a = {x["action_type"]: x["value"] for x in r.get("actions", [])}
        print(f"  {p}: {r.get('spend','0')} TL, gösterim {r.get('impressions',0)}, erişim {r.get('reach',0)}, link {r.get('inline_link_clicks',0)}, "
              f"lpv {a.get('landing_page_view',0)}, lead {a.get('lead',0)}, kayıt {a.get('offsite_conversion.fb_pixel_complete_registration',0)}")
    for s in get_all(f"{c['id']}/adsets", fields="name,effective_status,lifetime_budget,end_time"):
        print(f"  set: {s['name']} | {s['effective_status']} | {int(s.get('lifetime_budget') or 0)/100:.0f} | {s.get('end_time','')[:10]}")
    for a in get_all(f"{c['id']}/ads", fields="name,effective_status,configured_status,ad_review_feedback,issues_info"):
        print(f"  reklam: {a['name']} | {a['effective_status']} | {a.get('configured_status')}")
        if a.get("ad_review_feedback"):
            print(f"    İNCELEME: {a['ad_review_feedback']}")
        if a.get("issues_info"):
            print(f"    SORUN: {a['issues_info']}")
    if c["name"] == izle.KARAR_CAMP:
        for s in get_all(f"{c['id']}/adsets", fields="name,issues_info,learning_stage_info,targeting"):
            print(f"  set ayrıntı: issues={s.get('issues_info')} learning={s.get('learning_stage_info')}")
        r = (get(f"{c['id']}/insights", date_preset="today", fields="spend,impressions").get("data") or [{}])[0]
        print(f"  bugün: {r}")
acc = get(izle.AD_ACCOUNT, fields="account_status,disable_reason,amount_spent,spend_cap,balance,funding_source_details")
print("\nHESAP:", {k: acc.get(k) for k in ("account_status", "disable_reason", "spend_cap", "balance")},
      "| ödeme yöntemi:", (acc.get("funding_source_details") or {}).get("type"))
v = izle.rapor_verisi()
print("\nKPI:", [(k["etiket"], k["deger"], k.get("alt")) for k in v["kpi"]])
print("Özet:", v["ozet"])
print("Gerekenler:", v["gerekenler"])
print("Uyarılar:", [u["baslik"] + " / " + str(u.get("ayrinti", ""))[:200] for u in v["uyarilar"]])
print("Instagram:", [i["baslik"] for i in v["instagram"]])
print("Form kişi sayısı (24s):", len(v["form_kisiler"]))
y = izle.yarim_formlar()
print("Yarım form (24s):", None if y is None else len(y), "| adımlar:",
      None if y is None else sorted({x["stage"] for x in y}), "| telefonlu:", None if y is None else sum(1 for x in y if x["tel"]))
